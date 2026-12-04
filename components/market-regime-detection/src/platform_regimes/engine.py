"""Causal trailing-return rules with bounded hysteresis; no retrospective smoothing."""

import math
import statistics

from .common import day, integer, num, obj, precision, rows, stamp, text


@precision
def analyze(request):
    obj(
        request,
        [
            "observations",
            "window",
            "annualization",
            "bull_threshold",
            "bear_threshold",
            "volatility_threshold",
            "confirmation",
            "known_at",
        ],
    )
    window = integer(request["window"], 2, 252)
    annual = integer(request["annualization"], 1, 366)
    confirmation = integer(request["confirmation"], 1, 20)
    bull = float(num(request["bull_threshold"], minimum=0, maximum=1))
    bear = float(num(request["bear_threshold"], minimum=-1, maximum=0))
    high_vol = float(num(request["volatility_threshold"], minimum=0, maximum=10))
    known = stamp(request["known_at"])
    values = []
    dates = []
    state = "unknown"
    candidate = None
    streak = 0
    history = []
    last = ""
    for r in rows(request["observations"], maximum=10000):
        obj(r, ["date", "return", "available_at", "citation"])
        date = day(r["date"]).isoformat()
        value = float(num(r["return"], minimum=-1, maximum=10))
        available = stamp(r["available_at"])
        text(r["citation"], 2048)
        if date <= last or available[:10] < date:
            raise ValueError("Unique ordered dated returns required")
        last = date
        if available > known:
            continue
        values.append(value)
        dates.append(date)
        if len(values) < window:
            history.append(
                {
                    "date": date,
                    "state": "unknown",
                    "candidate": None,
                    "reason": "warmup",
                    "citation": r["citation"],
                }
            )
            continue
        sample = values[-window:]
        trend = math.prod(1 + x for x in sample) - 1
        vol = statistics.stdev(sample) * math.sqrt(annual)
        proposed = (
            "volatile"
            if vol >= high_vol
            else "bullish"
            if trend >= bull
            else "bearish"
            if trend <= bear
            else "sideways"
        )
        streak = streak + 1 if proposed == candidate else 1
        candidate = proposed
        if streak >= confirmation:
            state = proposed
        history.append(
            {
                "date": date,
                "state": state,
                "candidate": candidate,
                "candidate_streak": streak,
                "trailing_return": trend,
                "annualized_volatility": vol,
                "citation": r["citation"],
            }
        )
    return {
        "history": history,
        "method": "configured trailing rules, volatility precedence and confirmation hysteresis; labels never use future rows",
        "validation": "prefix invariance is tested; no empirically validated optimal regime thresholds or trading edge",
    }
