"""Exact normalized internal/external fill comparison and derived cash/position breaks."""

from .common import num, obj, precision, rows, text


def normalize(items):
    result = {}
    duplicates = []
    for fill in rows(items, maximum=10000, empty=True):
        obj(
            fill,
            ["execution_id", "order_id", "symbol", "currency", "side", "quantity", "price", "fee"],
        )
        identity = text(fill["execution_id"])
        for key in ["order_id", "symbol", "currency"]:
            text(fill[key])
        if (
            fill["side"] not in {"buy", "sell"}
            or num(fill["quantity"], minimum=0) <= 0
            or num(fill["price"], minimum=0) <= 0
        ):
            raise ValueError("Invalid signed execution quantity/price")
        num(fill["fee"], minimum=0)
        normalized = {**fill, **{k: str(num(fill[k])) for k in ["quantity", "price", "fee"]}}
        if identity in result:
            if any(
                num(normalized[k]) != num(result[identity][k]) for k in ["quantity", "price", "fee"]
            ) or any(
                normalized[k] != result[identity][k]
                for k in ["order_id", "symbol", "currency", "side"]
            ):
                raise ValueError("Conflicting duplicate execution")
            duplicates.append(identity)
            continue
        result[identity] = normalized
    return result, duplicates


def totals(records):
    positions = {}
    cash = {}
    for f in records.values():
        signed = num(f["quantity"]) * (1 if f["side"] == "buy" else -1)
        key = f["symbol"]
        positions[key] = positions.get(key, num("0")) + signed
        currency = f["currency"]
        cash[currency] = cash.get(currency, num("0")) - signed * num(f["price"]) - num(f["fee"])
    return positions, cash


@precision
def analyze(request):
    obj(request, ["internal", "external", "tolerance"])
    tolerance = num(request["tolerance"], minimum=0)
    internal, dup_i = normalize(request["internal"])
    external, dup_e = normalize(request["external"])
    breaks = []
    for identity in sorted(set(internal) | set(external)):
        left, right = internal.get(identity), external.get(identity)
        if left is None or right is None:
            breaks.append(
                {
                    "execution_id": identity,
                    "kind": "missing_internal" if left is None else "missing_external",
                }
            )
            continue
        fields = [k for k in ["order_id", "symbol", "currency", "side"] if left[k] != right[k]] + [
            k for k in ["quantity", "price", "fee"] if abs(num(left[k]) - num(right[k])) > tolerance
        ]
        if fields:
            breaks.append({"execution_id": identity, "kind": "mismatch", "fields": fields})
    pi, ci = totals(internal)
    pe, ce = totals(external)
    return {
        "reconciled": not breaks,
        "breaks": breaks,
        "duplicate_internal": dup_i,
        "duplicate_external": dup_e,
        "position_differences": {
            s: str(pi.get(s, num("0")) - pe.get(s, num("0"))) for s in sorted(set(pi) | set(pe))
        },
        "cash_differences": {
            c: str(ci.get(c, num("0")) - ce.get(c, num("0"))) for c in sorted(set(ci) | set(ce))
        },
        "policy": "exact execution IDs and explicit tolerance; no fuzzy trade matching or silent auto-resolution",
    }
