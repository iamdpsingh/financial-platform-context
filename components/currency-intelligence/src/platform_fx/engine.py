"""Single-reference FX quotes, freshness and auditable portfolio conversion."""

import re
from datetime import datetime
from decimal import ROUND_HALF_EVEN

from .common import integer, num, obj, precision, rows, stamp, text


def currency(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Z]{3}", value):
        raise ValueError("Three ASCII currency letters required")
    return value


@precision
def analyze(request):
    obj(
        request,
        [
            "reference_currency",
            "target_currency",
            "quotes",
            "positions",
            "known_at",
            "max_age_seconds",
            "minor_units",
        ],
    )
    base = currency(request["reference_currency"])
    target = currency(request["target_currency"])
    cutoff = stamp(request["known_at"])
    age = integer(request["max_age_seconds"], 1, 31 * 86400)
    units = integer(request["minor_units"], 0, 8)
    rates = {base: num("1")}
    citations = {}
    seen = set()
    for quote in rows(request["quotes"], empty=True):
        obj(quote, ["currency", "units_per_reference", "observed_at", "available_at", "citation"])
        code = currency(quote["currency"])
        observed = stamp(quote["observed_at"])
        available = stamp(quote["available_at"])
        rate = num(quote["units_per_reference"], minimum=0)
        text(quote["citation"], 2048)
        if code == base or code in seen or rate <= 0 or available < observed:
            raise ValueError("Ambiguous quote or invalid rate/time")
        seen.add(code)
        if max(observed, available) > cutoff:
            continue
        seconds = (
            datetime.fromisoformat(cutoff.replace("Z", "+00:00"))
            - datetime.fromisoformat(observed.replace("Z", "+00:00"))
        ).total_seconds()
        if seconds > age:
            continue
        rates[code] = rate
        citations[code] = quote["citation"]
    if target not in rates:
        raise ValueError("Missing or stale target quote")
    result = []
    total = num("0")
    ids = set()
    for position in rows(request["positions"]):
        obj(position, ["id", "currency", "amount"])
        identity = text(position["id"])
        code = currency(position["currency"])
        amount = num(position["amount"])
        if identity in ids or code not in rates:
            raise ValueError("Duplicate position or unavailable quote")
        ids.add(identity)
        cross = rates[target] / rates[code]
        converted = amount * cross
        total += converted
        result.append(
            {
                "id": identity,
                "source_currency": code,
                "amount": str(amount),
                "rate_target_per_source": str(cross),
                "converted": str(converted),
                "citations": [
                    citations[c] for c in dict.fromkeys([code, target]) if c in citations
                ],
            }
        )
    quantum = num("1").scaleb(-units)
    return {
        "target_currency": target,
        "positions": result,
        "unrounded_total": str(total),
        "rounded_total": str(total.quantize(quantum, rounding=ROUND_HALF_EVEN)),
        "rounding": "HALF_EVEN after portfolio aggregation; rates are reference observations, not executable bid/ask",
    }
