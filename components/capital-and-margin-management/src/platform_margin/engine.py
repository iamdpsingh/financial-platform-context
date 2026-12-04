"""Versioned simulated collateral haircuts, initial/maintenance and gross leverage checks."""

from .common import num, obj, precision, rows, stamp, text


@precision
def analyze(request):
    obj(request, ["rule", "known_at", "equity", "positions", "collateral"])
    rule = request["rule"]
    obj(
        rule,
        [
            "version",
            "effective_at",
            "available_at",
            "initial_rate",
            "maintenance_rate",
            "max_leverage",
            "haircuts",
            "citation",
        ],
    )
    text(rule["version"])
    text(rule["citation"], 2048)
    known = stamp(request["known_at"])
    initial = num(rule["initial_rate"], minimum=0, maximum=1)
    maintenance = num(rule["maintenance_rate"], minimum=0, maximum=1)
    leverage = num(rule["max_leverage"], minimum=0)
    equity = num(request["equity"])
    haircuts = obj(rule["haircuts"], [], rule["haircuts"])
    if (
        stamp(rule["available_at"]) > known
        or stamp(rule["effective_at"]) > known
        or initial < maintenance
        or leverage <= 0
    ):
        raise ValueError("Known effective valid simulated margin rule required")
    for kind, rate in haircuts.items():
        text(kind)
        num(rate, minimum=0, maximum=1)
    eligible = num("0")
    seen = set()
    for c in rows(request["collateral"], maximum=1000, empty=True):
        obj(c, ["id", "kind", "base_value"])
        identity = text(c["id"])
        value = num(c["base_value"], minimum=0)
        if identity in seen or c["kind"] not in haircuts:
            raise ValueError("Unique collateral with declared haircut required")
        seen.add(identity)
        eligible += value * (1 - num(haircuts[c["kind"]]))
    gross = num("0")
    seen = set()
    for p in rows(request["positions"], maximum=1000, empty=True):
        obj(p, ["id", "base_notional"])
        identity = text(p["id"])
        if identity in seen:
            raise ValueError("Duplicate margin position")
        seen.add(identity)
        gross += abs(num(p["base_notional"]))
    initial_required = gross * initial
    maintenance_required = gross * maintenance
    capital = min(equity, eligible)
    margin_call = (
        max(num("0"), initial_required - capital) if capital < maintenance_required else num("0")
    )
    leverage_breach = equity <= 0 and gross > 0 or equity > 0 and gross / equity > leverage
    return {
        "rule_version": rule["version"],
        "rule_citation": rule["citation"],
        "eligible_collateral": str(eligible),
        "capital_available": str(capital),
        "gross_notional": str(gross),
        "initial_required": str(initial_required),
        "maintenance_required": str(maintenance_required),
        "new_risk_allowed": capital >= initial_required and equity > 0 and not leverage_breach,
        "maintenance_breached": capital < maintenance_required,
        "margin_call_to_initial": str(margin_call),
        "leverage": None if equity <= 0 else str(gross / equity),
        "leverage_breached": bool(leverage_breach),
        "assumption": "all amounts preconverted to one base currency; collateral/equity overlap counted by min, declared simulation rules not live venue requirements",
    }
