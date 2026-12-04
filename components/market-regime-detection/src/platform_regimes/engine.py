"""Causal trailing-return rules with bounded hysteresis; no retrospective smoothing."""

import math
import statistics

from .common import day, integer, num, obj, precision, rows, stamp, text
from .models import bayesian_online_changepoint, fit_causal_gaussian_hmm, gmm_bic_select


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("mode") in {"hmm", "bocpd", "gmm"}:
        mode = request["mode"]
        known = stamp(request["known_at"])
        obs_rows = rows(request["observations"], maximum=10000)
        eligible = []
        last = ""
        for r in obs_rows:
            obj(r, ["date", "return", "available_at", "citation"])
            date = day(r["date"]).isoformat()
            value = float(num(r["return"], minimum=-1, maximum=10))
            available = stamp(r["available_at"])
            text(r["citation"], 2048)
            if date <= last or available[:10] < date:
                raise ValueError("Unique ordered dated returns required")
            last = date
            if available <= known:
                eligible.append({"date": date, "return": value, "citation": r["citation"]})
        returns = [item["return"] for item in eligible]
        if mode == "hmm":
            hmm = fit_causal_gaussian_hmm(
                returns,
                n_states=int(request.get("n_states", 3)),
                train_end=request.get("train_end"),
            )
            return {
                "mode": "hmm",
                "dates": [item["date"] for item in eligible],
                **hmm,
            }
        if mode == "bocpd":
            bocpd = bayesian_online_changepoint(
                returns,
                hazard=float(request.get("hazard", 0.02)),
            )
            return {
                "mode": "bocpd",
                "dates": [item["date"] for item in eligible],
                **bocpd,
            }
        gmm = gmm_bic_select(returns, max_states=int(request.get("max_states", 4)))
        return {"mode": "gmm", "dates": [item["date"] for item in eligible], **gmm}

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
