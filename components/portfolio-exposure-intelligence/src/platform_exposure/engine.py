"""Explicit base-value/delta exposures with replacing fund look-through."""

from .common import num, obj, precision, rows, text


@precision
def analyze(request):
    obj(request, ["nav", "positions"])
    nav = num(request["nav"], minimum=0)
    if nav <= 0:
        raise ValueError("Positive NAV required")
    groups = {key: {} for key in ["country", "sector", "currency"]}
    seen = set()
    leaves = []
    market_value = num("0")
    for position in rows(request["positions"], maximum=1000):
        obj(
            position,
            [
                "id",
                "kind",
                "base_value",
                "base_delta_exposure",
                "country",
                "sector",
                "currency",
                "lookthrough",
            ],
        )
        identity = text(position["id"])
        value = num(position["base_value"])
        delta = num(position["base_delta_exposure"])
        kind = position["kind"]
        if identity in seen or kind not in {"cash", "equity", "future", "option", "fund"}:
            raise ValueError("Unique supported position required")
        seen.add(identity)
        market_value += value
        amount = delta if kind in {"future", "option"} else value
        children = rows(position["lookthrough"], maximum=100, empty=True)
        if children and kind != "fund":
            raise ValueError("Only funds use replacing look-through")
        if children:
            weight = num("0")
            for index, child in enumerate(children):
                obj(child, ["weight", "country", "sector", "currency"])
                fraction = num(child["weight"], minimum=-10, maximum=10)
                weight += fraction
                leaves.append(
                    {
                        "id": f"{identity}:{index}",
                        "amount": amount * fraction,
                        **{k: child[k] for k in groups},
                    }
                )
            if abs(weight - 1) > num("0.000000000001"):
                raise ValueError("Look-through weights must sum to one")
        else:
            leaves.append({"id": identity, "amount": amount, **{k: position[k] for k in groups}})
    net = sum((p["amount"] for p in leaves), num("0"))
    gross = sum((abs(p["amount"]) for p in leaves), num("0"))
    for p in leaves:
        for category in groups:
            label = p[category] or "UNKNOWN"
            text(label)
            groups[category][label] = groups[category].get(label, num("0")) + p["amount"]
    return {
        "nav": str(nav),
        "net_exposure": str(net),
        "gross_exposure": str(gross),
        "gross_leverage": str(gross / nav),
        "market_value_residual_to_nav": str(market_value - nav),
        "by_category": {
            k: {
                label: {"amount": str(v), "fraction_nav": str(v / nav)}
                for label, v in values.items()
            }
            for k, values in groups.items()
        },
        "leaves": [{**p, "amount": str(p["amount"])} for p in leaves],
        "assumption": "all monetary inputs already in one base currency; derivative delta exposure supplied, look-through replaces parent and may contain signed weights",
    }
