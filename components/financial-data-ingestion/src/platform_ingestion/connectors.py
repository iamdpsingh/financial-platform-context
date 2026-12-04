"""Live-ready external data connectors (connector-source-v2) with offline replay and PIT capture."""

import json
import os
import re
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import defusedxml.ElementTree as ET
import httpx
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .common import ComponentError, canonical, sha, stamp
from .contract import Name

CONNECTOR_STATE_SCHEMA = """
CREATE TABLE IF NOT EXISTS connector_state(
    connector_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    etag TEXT,
    last_modified TEXT,
    cursor TEXT,
    last_version TEXT,
    last_run_at TEXT NOT NULL
);
"""
MAX_BYTES = 10 * 1024 * 1024
SECRET_ENV_PREFIX = "INGESTION_SECRET_"  # noqa: S105 — env var prefix, not a secret


class ConnectorConfig(BaseModel):
    """Strict connector-source-v2 definition."""

    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[2] = 2
    connector_id: Name
    provider: Literal[
        "sec_edgar",
        "fred",
        "yahoo_finance",
        "alpha_vantage",
        "rss_news",
        "generic_json",
    ]
    endpoint: str = Field(min_length=8, max_length=2048)
    allowed_hosts: list[str] = Field(default_factory=list, max_length=32)
    params: dict[str, str] = Field(default_factory=dict, max_length=64)
    headers: dict[str, str] = Field(default_factory=dict, max_length=32)
    auth_secret_alias: Name | None = None
    auth_header: str | None = Field(default=None, min_length=1, max_length=64)
    auth_query_param: str | None = Field(default=None, min_length=1, max_length=64)
    rate_limit_per_sec: float = Field(default=5.0, gt=0.0, le=100.0)
    max_retries: int = Field(default=2, ge=0, le=5)
    timeout_seconds: float = Field(default=5.0, gt=0.0, le=30.0)
    user_agent: str = Field(
        default="financial-platform-ingestion/0.2", min_length=3, max_length=256
    )
    rights_declaration: str = Field(min_length=3, max_length=512)
    replay_fixture_path: str | None = Field(default=None, min_length=1, max_length=1024)

    @model_validator(mode="after")
    def validate_endpoint_and_auth(self):
        parsed = urlsplit(self.endpoint)
        if parsed.scheme not in {"https", "http"} or not parsed.hostname:
            raise ComponentError("Connector endpoint must be a valid HTTP(S) URL")
        if parsed.username or parsed.password or parsed.fragment:
            raise ComponentError("Embedded credentials and URL fragments are forbidden")
        if parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "::1", "localhost"}:
            raise ComponentError("Plain HTTP connectors are restricted to loopback hosts")
        if self.allowed_hosts and parsed.hostname not in set(self.allowed_hosts):
            raise ComponentError("Connector host is not in allowed_hosts")
        if self.auth_secret_alias is not None and not (self.auth_header or self.auth_query_param):
            raise ComponentError("auth_secret_alias requires auth_header or auth_query_param")
        return self


class TokenBucket:
    """Monotonic-clock rate limiter for connector calls."""

    def __init__(self, rate_per_sec: float, *, clock=time.monotonic, sleep=time.sleep):
        self.min_interval = 1.0 / rate_per_sec
        self.clock = clock
        self.sleep = sleep
        self._last: float | None = None

    def acquire(self):
        now_t = self.clock()
        if self._last is not None:
            wait = self.min_interval - (now_t - self._last)
            if wait > 0:
                self.sleep(wait)
        self._last = self.clock()


def resolve_secret(alias: str, secrets: dict[str, str] | None = None) -> str:
    """Resolve an auth secret from explicit mapping or environment without logging it."""
    if secrets and alias in secrets and secrets[alias]:
        return secrets[alias]
    env_key = SECRET_ENV_PREFIX + re.sub(r"[^A-Z0-9_]", "_", alias.upper())
    value = os.environ.get(env_key, "")
    if not value:
        raise ComponentError(f"Missing required secret for alias '{alias}'")
    return value


def _date_to_utc(date_str: str, *, end_of_day: bool = False) -> str:
    if "T" in date_str:
        return stamp(date_str)
    suffix = "T23:59:59Z" if end_of_day else "T00:00:00Z"
    return stamp(f"{date_str}{suffix}")


def _rss_date_to_utc(raw: str | None, fallback: str) -> str:
    if not raw:
        return fallback
    raw = raw.strip()
    try:
        return stamp(raw)
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(raw)
        return stamp(dt)
    except (TypeError, ValueError) as exc:
        raise ComponentError(f"Invalid feed timestamp: {raw}") from exc


def _normalize_sec_edgar(payload: dict) -> tuple[list[dict], list[dict]]:
    rows: list[dict] = []
    bad: list[dict] = []
    if "facts" in payload and isinstance(payload["facts"], dict):
        cik = str(payload.get("cik", "unknown"))
        for taxonomy, tags in payload["facts"].items():
            if not isinstance(tags, dict):
                continue
            for tag, tag_obj in tags.items():
                units = tag_obj.get("units", {}) if isinstance(tag_obj, dict) else {}
                for unit, entries in units.items():
                    if not isinstance(entries, list):
                        continue
                    for idx, entry in enumerate(entries):
                        if not isinstance(entry, dict) or "val" not in entry or "end" not in entry:
                            bad.append({"idx": idx, "tag": tag, "reason": "missing_fields"})
                            continue
                        filed = entry.get("filed") or entry["end"]
                        accn = entry.get("accn", f"row-{idx}")
                        rows.append(
                            {
                                "id": f"sec:{cik}:{taxonomy}:{tag}:{unit}:{accn}:{entry['end']}",
                                "cik": cik,
                                "taxonomy": taxonomy,
                                "tag": tag,
                                "unit": unit,
                                "value": str(entry["val"]),
                                "form": str(entry.get("form", "")),
                                "event_time": _date_to_utc(str(entry["end"])),
                                "available_at": _date_to_utc(str(filed), end_of_day=True),
                            }
                        )
        return rows, bad
    recent = payload.get("filings", {}).get("recent", {}) if isinstance(payload, dict) else {}
    accessions = recent.get("accessionNumber", [])
    dates = recent.get("filingDate", [])
    forms = recent.get("form", [])
    docs = recent.get("primaryDocument", [])
    cik = str(payload.get("cik", "unknown"))
    for idx, accn in enumerate(accessions):
        if idx >= len(dates):
            bad.append({"idx": idx, "reason": "missing_filing_date"})
            continue
        fdate = str(dates[idx])
        rows.append(
            {
                "id": f"sec:{cik}:filing:{accn}",
                "cik": cik,
                "accession": str(accn),
                "form": str(forms[idx]) if idx < len(forms) else "",
                "primary_document": str(docs[idx]) if idx < len(docs) else "",
                "event_time": _date_to_utc(fdate),
                "available_at": _date_to_utc(fdate, end_of_day=True),
            }
        )
    return rows, bad


def _normalize_fred(payload: dict, source_name: str) -> tuple[list[dict], list[dict]]:
    rows: list[dict] = []
    bad: list[dict] = []
    observations = payload.get("observations")
    if not isinstance(observations, list):
        raise ComponentError("FRED payload requires 'observations' list")
    for idx, obs in enumerate(observations):
        if not isinstance(obs, dict) or "date" not in obs or "value" not in obs:
            bad.append({"idx": idx, "reason": "invalid_observation"})
            continue
        val = str(obs["value"]).strip()
        if val in {"", "."}:
            bad.append({"idx": idx, "date": str(obs["date"]), "reason": "missing_value"})
            continue
        day = str(obs["date"])
        rows.append(
            {
                "id": f"fred:{source_name}:{day}",
                "date": day,
                "value": val,
                "event_time": _date_to_utc(day),
                "available_at": _date_to_utc(day, end_of_day=True),
            }
        )
    return rows, bad


def _normalize_yahoo(payload: dict) -> tuple[list[dict], list[dict]]:
    from datetime import UTC, datetime

    rows: list[dict] = []
    bad: list[dict] = []
    results = payload.get("chart", {}).get("result")
    if not isinstance(results, list) or not results:
        raise ComponentError("Yahoo Finance payload missing chart.result")
    result = results[0]
    symbol = str(result.get("meta", {}).get("symbol", "UNKNOWN"))
    timestamps = result.get("timestamp", [])
    quotes = result.get("indicators", {}).get("quote", [{}])[0]
    opens = quotes.get("open", [])
    highs = quotes.get("high", [])
    lows = quotes.get("low", [])
    closes = quotes.get("close", [])
    volumes = quotes.get("volume", [])
    for idx, ts in enumerate(timestamps):
        if not isinstance(ts, int | float):
            bad.append({"idx": idx, "reason": "invalid_timestamp"})
            continue
        c_val = closes[idx] if idx < len(closes) else None
        if c_val is None:
            bad.append({"idx": idx, "ts": str(ts), "reason": "null_close"})
            continue
        iso = stamp(datetime.fromtimestamp(int(ts), tz=UTC))
        rows.append(
            {
                "id": f"yahoo:{symbol}:{int(ts)}",
                "symbol": symbol,
                "open": str(opens[idx] if idx < len(opens) and opens[idx] is not None else c_val),
                "high": str(highs[idx] if idx < len(highs) and highs[idx] is not None else c_val),
                "low": str(lows[idx] if idx < len(lows) and lows[idx] is not None else c_val),
                "close": str(c_val),
                "volume": str(
                    volumes[idx] if idx < len(volumes) and volumes[idx] is not None else 0
                ),
                "event_time": iso,
                "available_at": iso,
            }
        )
    return rows, bad


def _normalize_alpha_vantage(payload: dict, source_name: str) -> tuple[list[dict], list[dict]]:
    rows: list[dict] = []
    bad: list[dict] = []
    series_key = next((k for k in payload if "Time Series" in k), None)
    if series_key is None or not isinstance(payload[series_key], dict):
        raise ComponentError("Alpha Vantage payload missing Time Series section")
    symbol = str(payload.get("Meta Data", {}).get("2. Symbol", source_name))
    for day, bar in sorted(payload[series_key].items()):
        if not isinstance(bar, dict):
            bad.append({"day": str(day), "reason": "invalid_bar"})
            continue
        close_val = bar.get("4. close") or bar.get("close")
        if close_val is None:
            bad.append({"day": str(day), "reason": "missing_close"})
            continue
        rows.append(
            {
                "id": f"av:{symbol}:{day}",
                "symbol": symbol,
                "open": str(bar.get("1. open", close_val)),
                "high": str(bar.get("2. high", close_val)),
                "low": str(bar.get("3. low", close_val)),
                "close": str(close_val),
                "volume": str(bar.get("5. volume", bar.get("6. volume", "0"))),
                "event_time": _date_to_utc(str(day)),
                "available_at": _date_to_utc(str(day), end_of_day=True),
            }
        )
    return rows, bad


def _normalize_rss_news(data: bytes, captured_at: str) -> tuple[list[dict], list[dict]]:
    root = ET.fromstring(data)
    rows: list[dict] = []
    bad: list[dict] = []
    items = root.findall(".//item")
    if items:
        for idx, item in enumerate(items):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            guid = (item.findtext("guid") or link or f"item-{idx}").strip()
            pub = _rss_date_to_utc(item.findtext("pubDate"), captured_at)
            if not title:
                bad.append({"idx": idx, "reason": "empty_title"})
                continue
            rows.append(
                {
                    "id": guid,
                    "title": title,
                    "link": link,
                    "summary": (item.findtext("description") or "").strip(),
                    "event_time": pub,
                    "available_at": captured_at,
                }
            )
        return rows, bad
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entries = root.findall(".//atom:entry", ns) or root.findall(".//entry")
    for idx, entry in enumerate(entries):
        title = (
            entry.findtext("atom:title", namespaces=ns) or entry.findtext("title") or ""
        ).strip()
        guid = (
            entry.findtext("atom:id", namespaces=ns) or entry.findtext("id") or f"entry-{idx}"
        ).strip()
        pub_raw = (
            entry.findtext("atom:updated", namespaces=ns)
            or entry.findtext("atom:published", namespaces=ns)
            or entry.findtext("updated")
            or entry.findtext("published")
        )
        pub = _rss_date_to_utc(pub_raw, captured_at)
        if not title:
            bad.append({"idx": idx, "reason": "empty_title"})
            continue
        rows.append(
            {
                "id": guid,
                "title": title,
                "event_time": pub,
                "available_at": captured_at,
            }
        )
    return rows, bad


def normalize_provider_payload(
    provider: str, data: bytes, *, source_name: str, captured_at: str
) -> tuple[list[dict], list[dict]]:
    """Normalize provider-specific JSON/XML bytes into flat captured-fact rows."""
    if provider == "rss_news":
        return _normalize_rss_news(data, captured_at)
    payload = json.loads(data.decode("utf-8"), parse_float=str)
    if provider == "sec_edgar":
        return _normalize_sec_edgar(payload)
    if provider == "fred":
        return _normalize_fred(payload, source_name)
    if provider == "yahoo_finance":
        return _normalize_yahoo(payload)
    if provider == "alpha_vantage":
        return _normalize_alpha_vantage(payload, source_name)
    items = payload if isinstance(payload, list) else payload.get("records")
    if not isinstance(items, list):
        raise ComponentError("generic_json payload must be a list or contain 'records'")
    return items, []


def _ensure_connector_table(ingestor):
    with ingestor.db.transaction() as db:
        db.executescript(CONNECTOR_STATE_SCHEMA)


def _fetch_connector_bytes(
    ingestor,
    config: ConnectorConfig,
    *,
    transport=None,
    secrets: dict[str, str] | None = None,
    clock=time.monotonic,
    sleep=time.sleep,
) -> tuple[bytes, bool]:
    _ensure_connector_table(ingestor)
    if config.replay_fixture_path:
        path = Path(config.replay_fixture_path)
        data = path.read_bytes()
        if len(data) > MAX_BYTES:
            raise ComponentError("Replay fixture exceeds capture limit")
        version = ingestor.blob(data)
        with ingestor.db.transaction() as db:
            db.execute(
                "INSERT INTO connector_state VALUES (?,?,?,?,?,?,?) "
                "ON CONFLICT(connector_id) DO UPDATE SET last_version=excluded.last_version,last_run_at=excluded.last_run_at",
                (config.connector_id, config.provider, None, None, None, version, ingestor.clock()),
            )
        return data, False

    with ingestor.db.transaction() as db:
        prior = db.execute(
            "SELECT * FROM connector_state WHERE connector_id=?", (config.connector_id,)
        ).fetchone()
    headers = {"User-Agent": config.user_agent, **config.headers}
    params = dict(config.params)
    if prior:
        if prior["etag"]:
            headers["If-None-Match"] = prior["etag"]
        if prior["last_modified"]:
            headers["If-Modified-Since"] = prior["last_modified"]
    if config.auth_secret_alias is not None:
        secret = resolve_secret(config.auth_secret_alias, secrets)
        if config.auth_header:
            headers[config.auth_header] = secret
        if config.auth_query_param:
            params[config.auth_query_param] = secret

    limiter = TokenBucket(config.rate_limit_per_sec, clock=clock, sleep=sleep)
    client_kwargs = {
        "follow_redirects": False,
        "trust_env": False,
        "timeout": config.timeout_seconds,
    }
    if transport is not None:
        client_kwargs["transport"] = transport

    with httpx.Client(**client_kwargs) as client:
        for attempt in range(config.max_retries + 1):
            limiter.acquire()
            try:
                response = client.get(config.endpoint, params=params, headers=headers)
            except httpx.HTTPError as exc:
                if attempt >= config.max_retries:
                    raise ComponentError("Connector transport failure") from exc
                sleep(2**attempt)
                continue

            if response.status_code == 304 and prior and prior["last_version"]:
                blob_path = ingestor.root / "raw" / prior["last_version"]
                if blob_path.is_symlink() or sha(blob_path.read_bytes()) != prior["last_version"]:
                    raise ComponentError("Cached connector blob integrity failure")
                return blob_path.read_bytes(), True
            if response.status_code in {429, 500, 502, 503, 504}:
                if attempt >= config.max_retries:
                    raise ComponentError(f"Connector HTTP {response.status_code}")
                retry_after = response.headers.get("Retry-After", "")
                sleep(min(5, int(retry_after)) if retry_after.isdigit() else 2**attempt)
                continue
            if response.status_code >= 400:
                raise ComponentError(f"Connector HTTP {response.status_code}")

            data = response.content
            if len(data) > MAX_BYTES:
                raise ComponentError("Connector response exceeds capture limit")
            version = ingestor.blob(data)
            with ingestor.db.transaction() as db:
                db.execute(
                    "INSERT INTO connector_state VALUES (?,?,?,?,?,?,?) "
                    "ON CONFLICT(connector_id) DO UPDATE SET etag=excluded.etag,"
                    "last_modified=excluded.last_modified,last_version=excluded.last_version,"
                    "last_run_at=excluded.last_run_at",
                    (
                        config.connector_id,
                        config.provider,
                        response.headers.get("ETag"),
                        response.headers.get("Last-Modified"),
                        None,
                        version,
                        ingestor.clock(),
                    ),
                )
            return data, False
    raise ComponentError("Connector retries exhausted")


def run_connector(
    ingestor,
    config_data: dict,
    *,
    transport=None,
    secrets: dict[str, str] | None = None,
    clock=time.monotonic,
    sleep=time.sleep,
) -> dict:
    """Execute a connector-source-v2 fetch, normalize rows, and ingest into captured-fact-v1."""
    config = ConnectorConfig.model_validate(config_data)
    raw_bytes, not_modified = _fetch_connector_bytes(
        ingestor, config, transport=transport, secrets=secrets, clock=clock, sleep=sleep
    )
    captured_at = ingestor.clock()
    rows, provider_quarantined = normalize_provider_payload(
        config.provider, raw_bytes, source_name=config.connector_id, captured_at=captured_at
    )
    for row in rows:
        row.setdefault("rights", config.rights_declaration)
    ndjson_bytes = "\n".join(canonical(row) for row in rows).encode("utf-8") if rows else b""
    summary = (
        ingestor.ingest({"name": config.connector_id, "format": "ndjson"}, ndjson_bytes)
        if ndjson_bytes
        else {
            "source": config.connector_id,
            "source_version": sha(raw_bytes),
            "mapping": "",
            "cursor": 0,
            "total": 0,
            "complete": True,
            "processed": 0,
            "inserted": 0,
            "quarantined": 0,
        }
    )
    summary.update(
        {
            "connector_id": config.connector_id,
            "provider": config.provider,
            "raw_source_version": sha(raw_bytes),
            "not_modified": not_modified,
            "provider_skipped": len(provider_quarantined),
            "rights_declaration": config.rights_declaration,
        }
    )
    return summary
