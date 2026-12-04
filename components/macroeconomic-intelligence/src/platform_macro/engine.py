"""Immutable explicit macro vintages and conservative aggregation."""

import os

from .common import day, num, obj, precision, rows, stamp, text
from .journal import Journal


def validate(record):
    obj(record, ["id", "available_at", "payload"])
    stamp(record["available_at"])
    p = record["payload"]
    obj(p, ["series", "period", "value", "unit", "frequency", "seasonal_adjustment", "citation"])
    text(p["series"])
    day(p["period"])
    text(p["unit"])
    text(p["citation"], 2048)
    if p["frequency"] not in {"M", "Q", "A"} or p["seasonal_adjustment"] not in {"SA", "NSA"}:
        raise ValueError("Explicit frequency/adjustment required")
    if p["value"] is not None:
        num(p["value"])


@precision
def analyze(request):
    obj(request, ["action"], ["records", "known_at", "series", "aggregation", "expected_periods"])
    journal = Journal(os.environ.get("MACRO_ROOT", ".local/macro"), 10)
    if request["action"] == "ingest":
        for record in rows(request["records"], maximum=1000):
            validate(record)
        return {"receipts": journal.append(request["records"])}
    if request["action"] != "as-of":
        raise ValueError("Unknown action")
    selected = {}
    series = text(request["series"])
    for record in journal.known(stamp(request["known_at"])):
        p = record["payload"]
        if p["series"] != series:
            continue
        previous = selected.get(p["period"])
        if previous and stamp(record["available_at"]) == stamp(previous["available_at"]):
            raise ValueError("Ambiguous simultaneous vintage")
        if previous is None or stamp(record["available_at"]) > stamp(previous["available_at"]):
            selected[p["period"]] = record
    result = sorted(selected.values(), key=lambda r: r["payload"]["period"])
    contracts = {
        (r["payload"]["unit"], r["payload"]["frequency"], r["payload"]["seasonal_adjustment"])
        for r in result
    }
    if len(contracts) > 1:
        raise ValueError("Mixed macro definitions")
    aggregation = request.get("aggregation", "none")
    aggregate = None
    if aggregation != "none":
        if aggregation not in {"sum", "mean", "last"}:
            raise ValueError("Unknown aggregation")
        expected = [day(d).isoformat() for d in rows(request["expected_periods"])]
        if (
            len(set(expected)) != len(expected)
            or set(expected) != set(selected)
            or any(r["payload"]["value"] is None for r in result)
        ):
            raise ValueError("Complete declared periods required")
        values = [num(r["payload"]["value"]) for r in result]
        aggregate = (
            values[-1]
            if aggregation == "last"
            else sum(values, num("0")) / (len(values) if aggregation == "mean" else 1)
        )
    return {
        "series": series,
        "observations": result,
        "aggregate": None if aggregate is None else str(aggregate),
        "aggregation": aggregation,
        "contract": list(next(iter(contracts))) if contracts else None,
    }
