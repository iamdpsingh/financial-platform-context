"""Vintage-aware rolling naive/drift/seasonal baselines with disclosed intervals."""

import math
import statistics

from .common import day, integer, num, obj, precision, rows, stamp, text
from .models import forecast_series, forecast_var


def point(values, h, model, season):
    if model == "naive":
        return values[-1]
    if model == "drift":
        return values[-1] + h * (values[-1] - values[0]) / (len(values) - 1)
    return values[-season + (h - 1) % season]


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("model") in {
        "sarimax",
        "ets",
        "ridge_lags",
        "var",
    }:
        model = request["model"]
        horizon = integer(request["horizon"], 1, 24)
        if model == "var":
            return forecast_var(
                request["series"], horizon=horizon, maxlags=int(request.get("maxlags", 2))
            )
        known = stamp(request["known_at"])
        obs = [
            r
            for r in rows(request["observations"], maximum=2000)
            if stamp(r["available_at"]) <= known and stamp(r["captured_at"]) <= known
        ]
        obs.sort(key=lambda r: (day(r["period"]).isoformat(), stamp(r["available_at"])))
        latest_by_period = {}
        for r in obs:
            latest_by_period[day(r["period"]).isoformat()] = float(num(r["value"]))
        periods = sorted(latest_by_period)
        values = [latest_by_period[p] for p in periods]
        res = forecast_series(
            values,
            horizon=horizon,
            model=model,
            season_length=int(request.get("season_length", 12)),
        )
        return {"periods_used": periods, **res}

    obj(
        request,
        ["observations", "periods", "origins", "horizon", "model", "season_length", "known_at"],
    )
    periods = [day(p).isoformat() for p in rows(request["periods"], maximum=1000)]
    origins = [stamp(o) for o in rows(request["origins"], maximum=100)]
    horizon = integer(request["horizon"], 1, 24)
    season = integer(request["season_length"], 1, 120)
    model = request["model"]
    known = stamp(request["known_at"])
    if (
        periods != sorted(set(periods))
        or len(set(origins)) != len(origins)
        or model not in {"naive", "drift", "seasonal-naive"}
    ):
        raise ValueError("Ordered periods, unique origins and explicit baseline model required")
    # Require regular monthly period-start grid; no implicit interpolation over gaps.
    parsed = [day(p) for p in periods]
    if any(p.day != 1 for p in parsed) or any(
        (b.year - a.year) * 12 + b.month - a.month != 1
        for a, b in zip(parsed, parsed[1:], strict=False)
    ):
        raise ValueError("Complete regular monthly grid required")
    observations = []
    keys = set()
    for r in rows(request["observations"]):
        obj(r, ["period", "available_at", "captured_at", "value", "revision", "citation"])
        period = day(r["period"]).isoformat()
        available = stamp(r["available_at"])
        captured = stamp(r["captured_at"])
        text(r["revision"])
        text(r["citation"], 2048)
        value = float(num(r["value"]))
        key = (period, available)
        if period not in periods or available > captured or key in keys or available[:10] < period:
            raise ValueError("Invalid observation vintage")
        keys.add(key)
        observations.append(
            {**r, "available_at": available, "captured_at": captured, "number": value}
        )

    def select(cutoff, first=False):
        selected = {}
        for r in observations:
            if max(r["available_at"], r["captured_at"]) > cutoff:
                continue
            previous = selected.get(r["period"])
            if previous is None or (
                (r["available_at"] < previous["available_at"])
                if first
                else (r["available_at"] > previous["available_at"])
            ):
                selected[r["period"]] = r
        return selected

    truth = select(known, first=True)
    folds = []
    errors = []
    baseline_errors = []
    covered = []
    for origin in origins:
        if origin > known:
            raise ValueError("Origin beyond known cutoff")
        training = select(origin)
        eligible = [p for p in periods if p <= origin[:10] and p in training]
        minimum = max(2, season if model == "seasonal-naive" else 2)
        if len(eligible) < minimum:
            raise ValueError("Insufficient available training observations")
        last = periods.index(eligible[-1])
        first = periods.index(eligible[0])
        if eligible != periods[first : last + 1] or last + horizon >= len(periods):
            raise ValueError("Missing training period or future grid")
        values = [training[p]["number"] for p in eligible]
        lag = season if model == "seasonal-naive" else 1
        innovations = [
            values[i] - point(values[:i], 1, model, season) for i in range(max(2, lag), len(values))
        ]
        sigma = statistics.stdev(innovations) if len(innovations) >= 2 else None
        for h in range(1, horizon + 1):
            target = periods[last + h]
            forecast = point(values, h, model, season)
            multiplier = (
                math.sqrt((h - 1) // season + 1)
                if model == "seasonal-naive"
                else math.sqrt(h * (1 + h / (len(values) - 1)))
                if model == "drift"
                else math.sqrt(h)
            )
            width = None if sigma is None else 1.96 * sigma * multiplier
            actual = truth.get(target)
            error = None if actual is None else forecast - actual["number"]
            interval = None if width is None else [forecast - width, forecast + width]
            if error is not None:
                errors.append(error)
                baseline_errors.append(values[-1] - actual["number"])
                if interval is not None:
                    covered.append(interval[0] <= actual["number"] <= interval[1])
            folds.append(
                {
                    "origin": origin,
                    "target_period": target,
                    "horizon": h,
                    "model": model,
                    "forecast": forecast,
                    "normal_95_interval": interval,
                    "first_release_actual": None if actual is None else actual["number"],
                    "error": error,
                    "training_vintages": [
                        {
                            "period": p,
                            "revision": training[p]["revision"],
                            "citation": training[p]["citation"],
                        }
                        for p in eligible
                    ],
                }
            )
    return {
        "forecasts": folds,
        "mae": None if not errors else statistics.mean(abs(e) for e in errors),
        "rmse": None if not errors else math.sqrt(statistics.mean(e * e for e in errors)),
        "naive_baseline_mae": None
        if not baseline_errors
        else statistics.mean(abs(e) for e in baseline_errors),
        "evaluated_count": len(errors),
        "empirical_interval_coverage": None if not covered else statistics.mean(covered),
        "interval_evaluation_count": len(covered),
        "limitation": "conditional normal innovation intervals and supplied vintage assertions; synthetic evaluation is not demonstrated economic forecast skill",
    }
