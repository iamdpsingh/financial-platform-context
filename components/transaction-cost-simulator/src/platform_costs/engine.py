"""Explicit signed half-spread, slippage, impact and commission components."""

from .almgren_chriss import optimal_execution_schedule
from .common import num, obj, precision


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("mode") == "almgren_chriss":
        return optimal_execution_schedule(
            float(request["total_shares"]),
            int(request["horizon_steps"]),
            volatility=float(request["volatility"]),
            eta_temp=float(request["eta_temp"]),
            gamma_perm=float(request.get("gamma_perm", 0.0)),
            risk_aversion=float(request["risk_aversion"]),
            tau=float(request.get("tau", 1.0)),
        )

    obj(
        request,
        [
            "side",
            "quantity",
            "reference_price",
            "half_spread",
            "slippage_bps",
            "impact_bps",
            "volume",
            "commission_bps",
            "commission_per_unit",
            "minimum_commission",
            "quote_basis",
        ],
    )
    side = request["side"]
    quantity = num(request["quantity"], minimum=0)
    reference = num(request["reference_price"], minimum=0)
    spread = num(request["half_spread"], minimum=0)
    slippage = num(request["slippage_bps"], minimum=0, maximum=10000)
    impact = num(request["impact_bps"], minimum=0, maximum=10000)
    volume = num(request["volume"], minimum=0)
    bps = num(request["commission_bps"], minimum=0, maximum=10000)
    per = num(request["commission_per_unit"], minimum=0)
    minimum = num(request["minimum_commission"], minimum=0)
    if (
        side not in {"buy", "sell"}
        or min(quantity, reference, volume) <= 0
        or request["quote_basis"] not in {"mid", "executable"}
        or request["quote_basis"] == "executable"
        and spread != 0
    ):
        raise ValueError(
            "Positive signed order/reference/volume and non-duplicated spread convention required"
        )
    spread_cost = spread
    slippage_cost = reference * slippage / 10000
    impact_cost = reference * impact / 10000 * (quantity / volume).sqrt()
    unit_cost = spread_cost + slippage_cost + impact_cost
    fill = reference + (1 if side == "buy" else -1) * unit_cost
    if fill <= 0:
        raise ValueError("Simulated execution price must stay positive")
    notional = fill * quantity
    commission = max(minimum, notional * bps / 10000 + quantity * per)
    total_cost = unit_cost * quantity + commission
    return {
        "side": side,
        "quantity": str(quantity),
        "reference_price": str(reference),
        "execution_price": str(fill),
        "execution_notional": str(notional),
        "spread_cost": str(spread_cost * quantity),
        "slippage_cost": str(slippage_cost * quantity),
        "impact_cost": str(impact_cost * quantity),
        "commission": str(commission),
        "total_cost_vs_reference": str(total_cost),
        "cash_change": str(-notional - commission if side == "buy" else notional - commission),
        "assumption": "square-root participation impact with declared coefficient; costs are simulated, not calibrated fills",
    }
