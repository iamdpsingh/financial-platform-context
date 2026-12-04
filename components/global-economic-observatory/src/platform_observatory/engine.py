"""Country comparison only within explicit compatible indicator definitions."""

from .common import day, num, obj, precision, rows, stamp, text


@precision
def analyze(request):
    obj(request, ["observations", "indicator", "period", "known_at", "countries"])
    indicator = text(request["indicator"])
    period = day(request["period"]).isoformat()
    known = stamp(request["known_at"])
    countries = [text(c) for c in rows(request["countries"], maximum=200)]
    if len(set(countries)) != len(countries):
        raise ValueError("Unique country identifiers required")
    selected = {}
    for raw in rows(request["observations"]):
        obj(
            raw,
            [
                "country",
                "indicator",
                "period",
                "value",
                "unit",
                "definition",
                "base_year",
                "currency",
                "frequency",
                "seasonal_adjustment",
                "available_at",
                "captured_at",
                "citation",
            ],
        )
        text(raw["country"])
        text(raw["indicator"])
        day(raw["period"])
        text(raw["unit"])
        text(raw["definition"])
        text(raw["citation"], 2048)
        num(raw["value"]) if raw["value"] is not None else None
        available = stamp(raw["available_at"])
        captured = stamp(raw["captured_at"])
        if available > captured:
            raise ValueError("Capture before publication")
        if (
            raw["indicator"] != indicator
            or raw["period"] != period
            or raw["country"] not in countries
            or max(available, captured) > known
        ):
            continue
        previous = selected.get(raw["country"])
        if previous and stamp(previous["available_at"]) == available:
            raise ValueError("Ambiguous country vintage")
        if previous is None or available > stamp(previous["available_at"]):
            selected[raw["country"]] = raw
    signatures = {
        (
            r["unit"],
            r["definition"],
            r["base_year"],
            r["currency"],
            r["frequency"],
            r["seasonal_adjustment"],
        )
        for r in selected.values()
    }
    if len(signatures) > 1:
        raise ValueError("Incompatible indicator definitions/currencies/base years/frequencies")
    values = [
        {
            "country": c,
            "value": selected[c]["value"],
            "citation": selected[c]["citation"],
            "available_at": stamp(selected[c]["available_at"]),
        }
        for c in countries
        if c in selected
    ]
    observed = [num(r["value"]) for r in values if r["value"] is not None]
    mean = None if not observed else str(sum(observed, num("0")) / len(observed))
    return {
        "indicator": indicator,
        "period": period,
        "countries": values,
        "missing_countries": [c for c in countries if c not in selected],
        "unweighted_mean": mean,
        "definition_contract": list(next(iter(signatures))) if signatures else None,
        "limitations": "no implicit FX/PPP/rebasing conversion, no missing-country imputation",
    }
