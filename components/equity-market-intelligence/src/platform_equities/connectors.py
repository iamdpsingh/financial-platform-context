"""Live-capable Yahoo Finance & Alpha Vantage raw OHLCV/actions market connectors."""

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import httpx

from .common import stamp, text

ALLOWED_HOSTS = {"query1.finance.yahoo.com", "query2.finance.yahoo.com", "www.alphavantage.co"}


def fetch_market_json(
    url: str,
    *,
    replay_path: str | None = None,
    secret_env: str | None = None,
    transport=None,
) -> dict:
    """Fetch market OHLCV/corporate-action JSON from allowlisted HTTPS endpoints or offline replay."""
    if replay_path is not None:
        return json.loads(Path(replay_path).read_text(encoding="utf-8"), parse_float=str)
    parsed = urlsplit(text(url, 2048))
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError("Market endpoint host not in HTTPS allowlist")
    if parsed.username or parsed.password or parsed.fragment:
        raise ValueError("Embedded credentials and URL fragments are forbidden")
    params = {}
    if secret_env:
        key = os.environ.get(secret_env, "")
        if not key:
            raise ValueError(f"Missing required market secret env '{secret_env}'")
        params["apikey"] = key
    kwargs = {"follow_redirects": False, "trust_env": False, "timeout": 10.0}
    if transport is not None:
        kwargs["transport"] = transport
    with httpx.Client(**kwargs) as client:
        resp = client.get(
            url, params=params, headers={"User-Agent": "financial-platform-equities/0.2"}
        )
        if resp.status_code >= 400:
            raise ValueError(f"Market connector HTTP {resp.status_code}")
        return json.loads(resp.content.decode("utf-8"), parse_float=str)


def yahoo_chart_to_request(
    payload: dict,
    *,
    sector: str = "Unknown",
    timezone: str = "America/New_York",
    known_at: str,
) -> dict:
    """Convert Yahoo Finance v8 chart JSON (with optional events.dividends/splits) to an equity analyze() request."""
    results = payload.get("chart", {}).get("result")
    if not isinstance(results, list) or not results:
        raise ValueError("Yahoo payload missing chart.result")
    res = results[0]
    meta = res.get("meta", {})
    symbol = str(meta.get("symbol", ""))
    currency = str(meta.get("currency", "USD"))
    zone = ZoneInfo(timezone)
    timestamps = res.get("timestamp", [])
    quotes = res.get("indicators", {}).get("quote", [{}])[0]
    bars = []
    sessions = []
    for idx, ts in enumerate(timestamps):
        c = quotes.get("close", [None])[idx] if idx < len(quotes.get("close", [])) else None
        if c is None:
            continue
        dt_utc = datetime.fromtimestamp(int(ts), tz=UTC)
        iso = stamp(dt_utc.isoformat())
        d = dt_utc.astimezone(zone).date().isoformat()
        if d in sessions:
            continue
        sessions.append(d)
        o = quotes.get("open", [c])[idx] or c
        h = quotes.get("high", [c])[idx] or c
        lo = quotes.get("low", [c])[idx] or c
        v = quotes.get("volume", [0])[idx] or 0
        bars.append(
            {
                "timestamp": iso,
                "available_at": iso,
                "open": str(o),
                "high": str(h),
                "low": str(lo),
                "close": str(c),
                "volume": int(v),
                "citation": f"yahoo:{symbol}:{int(ts)}",
            }
        )
    events = res.get("events", {})
    action_map: dict[str, dict] = {}
    for ts_key, div in events.get("dividends", {}).items():
        d = datetime.fromtimestamp(int(ts_key), tz=UTC).astimezone(zone).date().isoformat()
        if d in sessions:
            action_map[d] = {
                "date": d,
                "split_factor": "1",
                "dividend": str(div["amount"]),
                "available_at": f"{d}T21:00:00Z",
                "citation": f"yahoo:div:{symbol}:{d}",
            }
    for ts_key, sp in events.get("splits", {}).items():
        d = datetime.fromtimestamp(int(ts_key), tz=UTC).astimezone(zone).date().isoformat()
        if d in sessions:
            factor = float(sp["numerator"]) / float(sp["denominator"])
            entry = action_map.setdefault(
                d,
                {
                    "date": d,
                    "split_factor": "1",
                    "dividend": "0",
                    "available_at": f"{d}T21:00:00Z",
                    "citation": f"yahoo:split:{symbol}:{d}",
                },
            )
            entry["split_factor"] = str(factor)
    return {
        "symbol": symbol,
        "sector": sector,
        "currency": currency,
        "timezone": timezone,
        "price_basis": "raw",
        "bars": bars,
        "actions": list(action_map.values()),
        "expected_sessions": sorted(sessions),
        "known_at": stamp(known_at),
    }


def alpha_vantage_to_request(
    payload: dict,
    *,
    sector: str = "Unknown",
    currency: str = "USD",
    timezone: str = "America/New_York",
    known_at: str,
) -> dict:
    """Convert Alpha Vantage Time Series JSON into an equity analyze() request."""
    series_key = next((k for k in payload if "Time Series" in k), None)
    if series_key is None:
        raise ValueError("Alpha Vantage payload missing Time Series section")
    symbol = str(payload.get("Meta Data", {}).get("2. Symbol", ""))
    bars = []
    sessions = []
    for day_str, bar in sorted(payload[series_key].items()):
        sessions.append(day_str)
        ts = f"{day_str}T21:00:00Z"
        bars.append(
            {
                "timestamp": ts,
                "available_at": ts,
                "open": str(bar["1. open"]),
                "high": str(bar["2. high"]),
                "low": str(bar["3. low"]),
                "close": str(bar["4. close"]),
                "volume": int(bar.get("5. volume", bar.get("6. volume", 0))),
                "citation": f"alphavantage:{symbol}:{day_str}",
            }
        )
    return {
        "symbol": symbol,
        "sector": sector,
        "currency": currency,
        "timezone": timezone,
        "price_basis": "raw",
        "bars": bars,
        "actions": [],
        "expected_sessions": sessions,
        "known_at": stamp(known_at),
    }
