"""Historical portfolio loss quantiles and fractional-tail expected shortfall."""

import math

from .common import day, num, obj, precision, rows, text
from .tail_risk import cornish_fisher_var, evt_pot_var_es, liquidity_adjusted_var


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("mode") in {"evt", "cornish_fisher", "lvar"}:
        mode = request["mode"]
        if mode == "evt":
            return evt_pot_var_es(
                request["losses"],
                threshold_quantile=float(request.get("threshold_quantile", 0.85)),
                confidence=float(request.get("confidence", 0.99)),
            )
        if mode == "cornish_fisher":
            return cornish_fisher_var(
                request["returns"],
                confidence=float(request.get("confidence", 0.99)),
                nav=float(request.get("nav", 1.0)),
            )
        return liquidity_adjusted_var(
            float(request["base_var"]),
            positions=request["positions"],
            holding_days=float(request.get("holding_days", 1.0)),
        )

    obj(request, ["nav", "positions", "return_scenarios", "confidence"])
    nav = num(request["nav"], minimum=0)
    confidence = num(request["confidence"], minimum=0, maximum=1)
    if nav <= 0 or not 0 < confidence < 1:
        raise ValueError("Positive NAV and confidence strictly in (0,1) required")
    positions = {}
    counterparty = {}
    liquidation = num("0")
    for p in rows(request["positions"], maximum=100):
        obj(p, ["id", "weight", "counterparty", "liquidation_days"])
        identity = text(p["id"])
        weight = num(p["weight"])
        days = num(p["liquidation_days"], minimum=0)
        text(p["counterparty"])
        if identity in positions:
            raise ValueError("Duplicate risk position")
        positions[identity] = weight
        counterparty[p["counterparty"]] = (
            counterparty.get(p["counterparty"], num("0")) + abs(weight) * nav
        )
        liquidation += abs(weight) * days
    losses = []
    dates = set()
    for scenario in rows(request["return_scenarios"], maximum=10000):
        obj(scenario, ["date", "returns"])
        date = day(scenario["date"]).isoformat()
        obj(scenario["returns"], positions)
        if date in dates:
            raise ValueError("Duplicate historical scenario")
        dates.add(date)
        returns = {k: num(v, minimum=-1, maximum=10) for k, v in scenario["returns"].items()}
        losses.append(-nav * sum((w * returns[k] for k, w in positions.items()), num("0")))
    ordered = sorted(losses)
    n = len(ordered)
    index = max(0, math.ceil(confidence * n) - 1)
    var = ordered[index]
    tail_count = (1 - confidence) * n
    whole = int(tail_count)
    fraction = tail_count - whole
    descending = ordered[::-1]
    tail = sum(descending[:whole], num("0")) + (descending[whole] * fraction if fraction else 0)
    es = tail / tail_count
    gross = sum((abs(w) for w in positions.values()), num("0"))
    return {
        "confidence": str(confidence),
        "scenarios": n,
        "historical_var": str(var),
        "expected_shortfall": str(es),
        "worst_loss": str(ordered[-1]),
        "gross_leverage": str(gross),
        "largest_absolute_position_fraction_nav": str(max(abs(w) for w in positions.values())),
        "counterparty_absolute_exposure": {k: str(v) for k, v in counterparty.items()},
        "weighted_liquidation_days": None if gross == 0 else str(liquidation / gross),
        "convention": "nearest-rank loss VaR; ES averages exactly the worst (1-confidence)*N observations with fractional boundary mass; losses may be negative for all-gain samples; supplied aligned returns, no Basel/compliance claim",
    }
