"""Raw daily equity bars, explicit sessions/actions and gross return conventions."""

from datetime import datetime
from zoneinfo import ZoneInfo

from .common import day, integer, num, obj, precision, rows, stamp, text
from .connectors import alpha_vantage_to_request, fetch_market_json, yahoo_chart_to_request


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("action") == "fetch-and-analyze":
        provider = request["provider"]
        raw = request.get("payload") or fetch_market_json(
            request["url"],
            replay_path=request.get("replay_path"),
            secret_env=request.get("secret_env"),
        )
        if provider == "yahoo_finance":
            request = yahoo_chart_to_request(
                raw,
                sector=request.get("sector", "Unknown"),
                timezone=request.get("timezone", "America/New_York"),
                known_at=request["known_at"],
            )
        elif provider == "alpha_vantage":
            request = alpha_vantage_to_request(
                raw,
                sector=request.get("sector", "Unknown"),
                currency=request.get("currency", "USD"),
                timezone=request.get("timezone", "America/New_York"),
                known_at=request["known_at"],
            )
        else:
            raise ValueError("Unsupported equity connector provider")
    obj(
        request,
        [
            "symbol",
            "sector",
            "currency",
            "timezone",
            "price_basis",
            "bars",
            "actions",
            "expected_sessions",
            "known_at",
        ],
        ["delisting"],
    )
    for key in ("symbol", "sector", "currency"):
        text(request[key])
    if request["price_basis"] != "raw":
        raise ValueError("Raw unadjusted bars required to avoid double adjustment")
    zone = ZoneInfo(request["timezone"])
    cutoff = stamp(request["known_at"])
    sessions = [day(d).isoformat() for d in rows(request["expected_sessions"])]
    if sessions != sorted(set(sessions)):
        raise ValueError("Unique ordered explicit sessions required")
    bars = {}
    for raw in rows(request["bars"]):
        obj(
            raw, ["timestamp", "available_at", "open", "high", "low", "close", "volume", "citation"]
        )
        timestamp = stamp(raw["timestamp"])
        available = stamp(raw["available_at"])
        text(raw["citation"], 2048)
        if available < timestamp:
            raise ValueError("Bar available before observation")
        date = (
            datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            .astimezone(zone)
            .date()
            .isoformat()
        )
        if date not in sessions:
            raise ValueError("Observation outside supplied sessions")
        prices = {k: num(raw[k], minimum=0) for k in ("open", "high", "low", "close")}
        if (
            min(prices.values()) <= 0
            or prices["low"] > min(prices["open"], prices["close"])
            or prices["high"] < max(prices["open"], prices["close"])
            or prices["low"] > prices["high"]
        ):
            raise ValueError("Invalid OHLC")
        integer(raw["volume"], 0, 10**15)
        if max(timestamp, available) > cutoff:
            continue
        if date in bars:
            raise ValueError("Duplicate daily bar")
        bars[date] = {**raw, **prices, "date": date}
    actions = {}
    for raw in rows(request["actions"], empty=True):
        obj(raw, ["date", "split_factor", "dividend", "available_at", "citation"])
        date = day(raw["date"]).isoformat()
        split = num(raw["split_factor"], minimum=0)
        dividend = num(raw["dividend"], minimum=0)
        text(raw["citation"], 2048)
        if date not in sessions or split <= 0:
            raise ValueError("Invalid action date or split")
        if stamp(raw["available_at"]) > cutoff:
            continue
        if date in actions:
            raise ValueError("One consolidated action per session required")
        actions[date] = (split, dividend, raw["citation"])
    selected = sorted(bars)
    missing = [
        d for d in sessions if selected and selected[0] <= d <= selected[-1] and d not in bars
    ]
    if selected and selected[0] in actions:
        raise ValueError("First observation action needs prior bar")
    cumulative = num("1")
    adjustments = {}
    for date in reversed(selected):
        adjustments[date] = cumulative
        # Only actions with available bars can be safely incorporated.
        cumulative *= actions.get(date, (num("1"), num("0"), ""))[0]
    if any(date in missing for date in actions):
        raise ValueError("Action on missing bar cannot be adjusted safely")
    result = []
    index = num("1")
    previous = None
    for date in selected:
        bar = bars[date]
        split, dividend, cite = actions.get(date, (num("1"), num("0"), None))
        gap = previous is not None and sessions.index(date) != sessions.index(previous["date"]) + 1
        price_return = total_return = None
        if previous is not None and not gap:
            price_return = bar["close"] * split / previous["close"] - 1
            total_return = (bar["close"] + dividend) * split / previous["close"] - 1
            if index is not None:
                index *= 1 + total_return
        elif gap:
            index = None
        result.append(
            {
                "date": date,
                "raw_close": str(bar["close"]),
                "split_adjusted_close": str(bar["close"] / adjustments[date]),
                "split_adjusted_volume": str(num(bar["volume"]) * adjustments[date]),
                "price_return": None if price_return is None else str(price_return),
                "gross_total_return": None if total_return is None else str(total_return),
                "gross_total_return_index": None if index is None else str(index),
                "gap_before": gap,
                "citation": bar["citation"],
                "action_citation": cite,
            }
        )
        previous = bar
    terminal = None
    if "delisting" in request:
        raw = request["delisting"]
        obj(raw, ["date", "cash_per_share", "available_at", "citation"])
        date = day(raw["date"]).isoformat()
        cash = num(raw["cash_per_share"], minimum=0)
        text(raw["citation"], 2048)
        if not selected or date <= selected[-1]:
            raise ValueError("Terminal settlement must follow last bar")
        if stamp(raw["available_at"]) <= cutoff:
            terminal = {
                "date": date,
                "cash_per_share": str(cash),
                "return_from_last_close": str(cash / bars[selected[-1]]["close"] - 1),
                "citation": raw["citation"],
            }
    return {
        "symbol": request["symbol"],
        "sector": request["sector"],
        "currency": request["currency"],
        "bars": result,
        "missing_sessions": missing,
        "terminal_settlement": terminal,
        "convention": "gross dividends per post-split share reinvested at ex-date close; no tax/fees/FX; supplied session calendar, no live exchange feed",
    }
