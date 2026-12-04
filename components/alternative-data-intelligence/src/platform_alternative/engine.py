"""Explicit licensed aggregate CSV adapters with coverage and bias disclosures."""

import csv
import io

from .common import day, num, obj, precision, rows, stamp, text


@precision
def analyze(request):
    obj(
        request,
        [
            "kind",
            "source",
            "license",
            "allowed_use",
            "definition",
            "unit",
            "csv",
            "regions",
            "periods",
            "known_at",
        ],
    )
    if (
        request["kind"] not in {"shipping", "employment", "search"}
        or request["allowed_use"] != "research"
    ):
        raise ValueError("Supported aggregate adapter and explicit research permission required")
    for key in ["source", "license", "definition", "unit"]:
        text(request[key], 2048)
    if not isinstance(request["csv"], str) or len(request["csv"]) > 1_000_000:
        raise ValueError("Bounded aggregate CSV required")
    regions = [text(r) for r in rows(request["regions"], maximum=200)]
    periods = [day(p).isoformat() for p in rows(request["periods"], maximum=500)]
    cutoff = stamp(request["known_at"])
    if (
        len(set(regions)) != len(regions)
        or len(set(periods)) != len(periods)
        or len(regions) * len(periods) > 10000
    ):
        raise ValueError("Unique bounded coverage grid required")
    reader = csv.DictReader(io.StringIO(request["csv"]))
    if reader.fieldnames != [
        "region",
        "period",
        "value",
        "observed_units",
        "eligible_units",
        "available_at",
    ]:
        raise ValueError("Adapter column contract required")
    selected = {}
    citations = []
    for line, row in enumerate(reader, 2):
        obj(row, reader.fieldnames)
        region = text(row["region"])
        period = day(row["period"]).isoformat()
        available = stamp(row["available_at"])
        value = num(row["value"]) if row["value"] != "" else None
        observed = num(row["observed_units"], minimum=0)
        eligible = num(row["eligible_units"], minimum=0)
        if observed > eligible or eligible <= 0 or period > available[:10]:
            raise ValueError("Invalid aggregate coverage/time")
        if available > cutoff or region not in regions or period not in periods:
            continue
        key = (region, period)
        if key in selected:
            raise ValueError("Duplicate region-period; normalize source revisions first")
        selected[key] = {
            "region": region,
            "period": period,
            "value": None if value is None else str(value),
            "coverage": str(observed / eligible),
            "citation": {
                "source": request["source"],
                "line": line,
                "license_assertion": request["license"],
            },
        }
        citations.append(line)
    missing = [
        {"region": r, "period": p} for r in regions for p in periods if (r, p) not in selected
    ]
    return {
        "kind": request["kind"],
        "unit": request["unit"],
        "definition": request["definition"],
        "observations": list(selected.values()),
        "missing_cells": missing,
        "observed_cells": len(selected),
        "expected_cells": len(regions) * len(periods),
        "limitations": "license/coverage are operator assertions; aggregate sample is not a population estimate, no raw vessel/person or satellite-image inference",
    }
