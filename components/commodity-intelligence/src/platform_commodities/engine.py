"""Contract-specific commodity prices and explicit additive roll adjustments."""

from .common import day, num, obj, precision, rows, stamp, text

UNITS = {
    "barrel": ("volume", "158.987294928"),
    "gallon_us": ("volume", "3.785411784"),
    "liter": ("volume", "1"),
    "kg": ("mass", "1"),
    "metric_ton": ("mass", "1000"),
    "troy_ounce": ("mass", "0.0311034768"),
    "mmbtu": ("energy", "1"),
}


def conversion(source, target):
    if source not in UNITS or target not in UNITS or UNITS[source][0] != UNITS[target][0]:
        raise ValueError("Compatible explicit commodity units required")
    return num(UNITS[source][1]) / num(UNITS[target][1])


@precision
def analyze(request):
    obj(
        request,
        ["contracts", "observations", "rolls", "initial_contract", "target_unit", "known_at"],
    )
    cutoff = stamp(request["known_at"])
    contracts = {}
    series = {}
    for raw in rows(request["contracts"], maximum=100):
        obj(raw, ["id", "commodity", "currency", "unit", "expiry", "multiplier"])
        identity = text(raw["id"])
        text(raw["commodity"])
        text(raw["currency"])
        day(raw["expiry"])
        factor = conversion(raw["unit"], request["target_unit"])
        multiplier = num(raw["multiplier"], minimum=0)
        if multiplier <= 0 or identity in contracts:
            raise ValueError("Duplicate contract or nonpositive multiplier")
        contracts[identity] = {
            **raw,
            "factor": factor,
            "normalized_multiplier": multiplier * factor,
        }
    if len({(c["commodity"], c["currency"]) for c in contracts.values()}) != 1:
        raise ValueError("Single commodity/currency required")
    for raw in rows(request["observations"]):
        obj(raw, ["contract", "date", "price", "available_at", "citation"])
        c = contracts[raw["contract"]]
        date = day(raw["date"]).isoformat()
        text(raw["citation"], 2048)
        price = num(raw["price"])
        if date > c["expiry"]:
            raise ValueError("Observation after expiry")
        if stamp(raw["available_at"])[:10] < date:
            raise ValueError("Disclosure before observation date")
        if stamp(raw["available_at"]) > cutoff:
            continue
        key = (raw["contract"], date)
        if key in series:
            raise ValueError("Duplicate observation")
        normalized = price / c["factor"]
        series[key] = {
            "date": date,
            "contract": raw["contract"],
            "raw_price": str(price),
            "normalized_price": str(normalized),
            "contract_notional": str(normalized * c["normalized_multiplier"]),
            "citation": raw["citation"],
        }
    current = request["initial_contract"]
    if current not in contracts:
        raise ValueError("Initial contract missing")
    rolls = {}
    gaps = {}
    last = ""
    for roll in rows(request["rolls"], maximum=99, empty=True):
        obj(roll, ["date", "from", "to"])
        date = day(roll["date"]).isoformat()
        if (
            date <= last
            or roll["from"] != current
            or roll["to"] == current
            or roll["to"] not in contracts
        ):
            raise ValueError("Ordered contiguous roll chain required")
        if contracts[roll["to"]]["expiry"] <= contracts[current]["expiry"]:
            raise ValueError("Roll to later expiry required")
        if (current, date) not in series or (roll["to"], date) not in series:
            raise ValueError("Both roll-date prices required and known")
        gaps[date] = num(series[(roll["to"], date)]["normalized_price"]) - num(
            series[(current, date)]["normalized_price"]
        )
        rolls[date] = roll
        current = roll["to"]
        last = date
    current = request["initial_contract"]
    selected = []
    for date in sorted({date for _, date in series}):
        if date in rolls:
            current = rolls[date]["to"]
        if date > contracts[current]["expiry"]:
            raise ValueError("Active contract expired without roll")
        if (current, date) not in series:
            raise ValueError("Missing active-contract observation")
        raw = series[(current, date)]
        adjustment = sum((g for d, g in gaps.items() if d > date), num("0"))
        selected.append(
            {
                **raw,
                "back_adjusted_price": str(num(raw["normalized_price"]) + adjustment),
                "cumulative_additive_adjustment": str(adjustment),
            }
        )
    return {
        "unit": request["target_unit"],
        "currency": next(iter(contracts.values()))["currency"],
        "series": selected,
        "roll_gaps": {d: str(g) for d, g in gaps.items()},
        "policy": "explicit same-day switch; additive backward adjustment anchored to last contract, permits negative prices; adjusted levels are not executable prices or investment returns",
    }
