"""Live-capable SEC EDGAR JSON API and NSE/BSE disclosure connectors with offline replay."""

import json
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from .common import day, num, text

ALLOWED_HOSTS = {
    "sec": {"www.sec.gov", "data.sec.gov"},
    "nse": {"www.nseindia.com", "nsearchives.nseindia.com"},
    "bse": {"api.bseindia.com", "www.bseindia.com"},
}
MAX_BYTES = 5 * 1024 * 1024


def fetch_filing_bytes(
    url: str,
    *,
    exchange: str = "sec",
    user_agent: str = "financial-platform-filings/0.2 contact@example.org",
    replay_path: str | None = None,
    transport=None,
) -> bytes:
    """Fetch filing JSON/XML from allowlisted SEC/NSE/BSE HTTPS URL or deterministic replay file."""
    if replay_path is not None:
        raw = Path(replay_path).read_bytes()
        if len(raw) > MAX_BYTES:
            raise ValueError("Replay payload exceeds 5 MiB limit")
        return raw
    ex = exchange.lower()
    if ex not in ALLOWED_HOSTS:
        raise ValueError("Unsupported filing exchange")
    parsed = urlsplit(text(url, 2048))
    text(user_agent, 256)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS[ex]:
        raise ValueError(f"URL host not in {ex.upper()} HTTPS allowlist")
    if parsed.username or parsed.password or parsed.fragment:
        raise ValueError("Embedded credentials and URL fragments are forbidden")
    if ex == "sec" and "@" not in user_agent:
        raise ValueError("SEC EDGAR requests require a contact email in User-Agent")

    kwargs = {"follow_redirects": False, "trust_env": False, "timeout": 10.0}
    if transport is not None:
        kwargs["transport"] = transport
    headers = {"User-Agent": user_agent, "Accept": "application/json, application/xml, text/xml"}
    with httpx.Client(**kwargs) as client:
        resp = client.get(url, headers=headers)
        if resp.status_code >= 400:
            raise ValueError(f"Filing endpoint HTTP {resp.status_code}")
        raw = resp.content
    if len(raw) > MAX_BYTES:
        raise ValueError("Filing response exceeds 5 MiB limit")
    return raw


def extract_sec_companyfacts(
    payload: dict,
    *,
    source_url: str,
    concepts: list[str] | None = None,
) -> tuple[dict, list[dict]]:
    """Extract cited numeric facts from SEC EDGAR companyfacts JSON into v0.1 fact records."""
    if not isinstance(payload, dict) or not isinstance(payload.get("facts"), dict):
        raise ValueError("Invalid SEC companyfacts JSON")
    cik = str(payload.get("cik", "")).strip()
    if not cik:
        raise ValueError("SEC companyfacts missing CIK")
    concept_filter = set(concepts) if concepts else None
    facts: list[dict] = []
    latest_period = ""
    latest_filed = ""
    first_accn = ""
    idx = 0
    for taxonomy, tags in payload["facts"].items():
        if not isinstance(tags, dict):
            continue
        for tag, tag_obj in tags.items():
            full_concept = f"{taxonomy}:{tag}"
            if concept_filter and tag not in concept_filter and full_concept not in concept_filter:
                continue
            units = tag_obj.get("units", {}) if isinstance(tag_obj, dict) else {}
            for unit, entries in units.items():
                if not isinstance(entries, list):
                    continue
                for entry in entries:
                    if not isinstance(entry, dict) or "val" not in entry or "end" not in entry:
                        continue
                    end_d = day(str(entry["end"])).isoformat()
                    filed_d = day(str(entry.get("filed") or end_d)).isoformat()
                    accn = str(entry.get("accn") or f"sec-{cik}-{end_d}")
                    start_d = day(str(entry["start"])).isoformat() if entry.get("start") else None
                    if end_d > latest_period:
                        latest_period = end_d
                    if filed_d > latest_filed:
                        latest_filed = filed_d
                    if not first_accn:
                        first_accn = accn
                    facts.append(
                        {
                            "concept": full_concept,
                            "context": {
                                "entity": cik,
                                "start": start_d,
                                "end": end_d,
                                "dimensions": [],
                            },
                            "unit": str(unit),
                            "value": str(num(str(entry["val"]))),
                            "decimals": None,
                            "citation": {
                                "accession": accn,
                                "source_url": source_url,
                                "element_index": idx,
                                "context_ref": f"{taxonomy}:{tag}:{end_d}",
                            },
                        }
                    )
                    idx += 1
    if not facts:
        raise ValueError("No matching SEC facts extracted")
    meta = {
        "accession": f"sec-facts-{cik}-{first_accn}",
        "entity": cik,
        "period": latest_period,
        "available_at": f"{latest_filed}T21:00:00Z",
        "source_url": source_url,
    }
    return meta, facts


def extract_exchange_disclosure(
    payload: dict,
    *,
    exchange: str,
    symbol: str,
    source_url: str,
) -> tuple[dict, list[dict]]:
    """Normalize NSE/BSE corporate financial-result or filing JSON disclosures into cited facts."""
    ex = exchange.upper()
    if ex not in {"NSE", "BSE"}:
        raise ValueError("Exchange must be NSE or BSE")
    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("items"), list)
        or not payload["items"]
    ):
        raise ValueError("Exchange disclosure payload requires nonempty 'items' list")
    period = day(str(payload.get("period_end", ""))).isoformat()
    available_at = str(payload.get("disclosed_at") or f"{period}T18:30:00Z")
    accession = text(str(payload.get("accession") or f"{ex}-{symbol}-{period}"))
    currency = str(payload.get("currency", "INR"))
    facts: list[dict] = []
    for idx, item in enumerate(payload["items"]):
        if not isinstance(item, dict) or "concept" not in item or "value" not in item:
            raise ValueError("Invalid exchange disclosure line item")
        facts.append(
            {
                "concept": f"{ex}:{item['concept']}",
                "context": {
                    "entity": symbol,
                    "start": payload.get("period_start"),
                    "end": period,
                    "dimensions": [{"dimension": "exchange", "value": ex}],
                },
                "unit": str(item.get("unit", currency)),
                "value": str(num(str(item["value"]))),
                "decimals": item.get("decimals"),
                "citation": {
                    "accession": accession,
                    "source_url": source_url,
                    "element_index": idx,
                    "context_ref": f"{ex}:{symbol}:{period}",
                },
            }
        )
    meta = {
        "accession": accession,
        "entity": symbol,
        "period": period,
        "available_at": available_at,
        "source_url": source_url,
    }
    return meta, facts


def fetch_and_parse_json(
    url: str,
    *,
    exchange: str,
    user_agent: str,
    replay_path: str | None = None,
    transport=None,
) -> dict:
    raw = fetch_filing_bytes(
        url,
        exchange=exchange,
        user_agent=user_agent,
        replay_path=replay_path,
        transport=transport,
    )
    return json.loads(raw.decode("utf-8"), parse_float=str)
