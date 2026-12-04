"""Explicit calendar intersection, base-currency returns and lagged dependence."""

import statistics

from .common import day, integer, num, obj, precision, rows, stamp, text
from .models import engle_granger_cointegration, kalman_dynamic_hedge, pca_factor_model


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("mode") in {"cointegration", "kalman", "pca"}:
        mode = request["mode"]
        if mode == "cointegration":
            return engle_granger_cointegration(request["y"], request["x"])
        if mode == "kalman":
            return kalman_dynamic_hedge(
                request["y"],
                request["x"],
                delta=float(request.get("delta", 1e-4)),
                obs_var=float(request.get("obs_var", 1e-3)),
            )
        return pca_factor_model(request["series"], n_components=request.get("n_components"))

    obj(request, ["assets", "known_at", "base_currency", "lag", "minimum_pairs"])
    known = stamp(request["known_at"])
    text(request["base_currency"], 3)
    lag = integer(request["lag"], 0, 20)
    minimum = integer(request["minimum_pairs"], 3, 1000)
    series = {}
    all_dates = set()
    for asset in rows(request["assets"], maximum=50):
        obj(asset, ["id", "currency", "observations"])
        identity = text(asset["id"])
        text(asset["currency"], 3)
        if identity in series:
            raise ValueError("Duplicate asset")
        values = {}
        for r in rows(asset["observations"], maximum=1000):
            obj(r, ["date", "local_total_return", "fx_return_to_base", "available_at", "citation"])
            date = day(r["date"]).isoformat()
            local = num(r["local_total_return"], minimum=-1)
            fx = num(r["fx_return_to_base"], minimum=-1)
            text(r["citation"], 2048)
            available = stamp(r["available_at"])
            if (
                local <= -1
                or fx <= -1
                or available[:10] < date
                or asset["currency"] == request["base_currency"]
                and fx != 0
            ):
                raise ValueError("Invalid total/FX return convention")
            if available > known:
                continue
            if date in values:
                raise ValueError("Duplicate return date")
            values[date] = {"value": float((1 + local) * (1 + fx) - 1), "citation": r["citation"]}
            all_dates.add(date)
        series[identity] = values
    common = sorted(set.intersection(*(set(values) for values in series.values())))
    pairs = []
    for left in series:
        for right in series:
            if left >= right:
                continue
            dates = common[lag:]
            earlier = common[:-lag] if lag else common
            x = [series[left][d]["value"] for d in earlier]
            y = [series[right][d]["value"] for d in dates]
            if len(x) < minimum:
                correlation = beta = None
                reason = "insufficient_common_pairs"
            elif statistics.pvariance(x) == 0 or statistics.pvariance(y) == 0:
                correlation = beta = None
                reason = "constant_series"
            else:
                correlation = statistics.correlation(x, y)
                beta = statistics.covariance(x, y) / statistics.variance(x)
                reason = None
            pairs.append(
                {
                    "left": left,
                    "right": right,
                    "lag_observations": lag,
                    "pair_count": len(x),
                    "correlation": correlation,
                    "beta_right_on_left": beta,
                    "reason": reason,
                    "date_pairs": list(zip(earlier, dates, strict=True)),
                }
            )
    return {
        "base_currency": request["base_currency"],
        "common_dates": common,
        "dropped_dates": sorted(all_dates - set(common)),
        "base_returns": {
            name: {d: r["value"] for d, r in values.items() if d in common}
            for name, values in series.items()
        },
        "pairs": pairs,
        "limitation": "global date intersection and observation lag, no automatic calendar fill; supplied total returns/FX assumptions, correlation is not causality",
    }
