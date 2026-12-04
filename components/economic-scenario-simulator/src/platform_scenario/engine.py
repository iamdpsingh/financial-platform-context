"""Explicit, lagged linear driver-to-factor scenarios; no inferred economics."""

from decimal import Decimal

from .common import day, digest, integer, num, obj, precision, rows, stamp, text
from .evidence import identified, references, sources


@precision
def analyze(request):
    obj(
        request,
        ["as_of", "dates", "sources", "drivers", "factors", "mappings", "scenarios", "scales"],
    )
    as_of, evidence = sources(request)
    dates = [day(d) for d in rows(request["dates"], 120)]
    if dates != sorted(set(dates)) or dates[0].isoformat() <= as_of[:10]:
        raise ValueError("Strictly increasing future scenario dates required")
    horizon = len(dates)
    drivers = identified(request["drivers"], 100)
    for driver in drivers.values():
        obj(driver, ["id", "unit", "source_ids"])
        text(driver["unit"])
        references(driver["source_ids"], evidence)
    factors = identified(request["factors"], 100)
    baselines = {}
    bounds = {}
    for identity, factor in factors.items():
        obj(factor, ["id", "unit", "response", "baseline", "minimum", "maximum", "source_ids"])
        text(factor["unit"])
        if factor["response"] not in {"additive", "relative"}:
            raise ValueError("Unknown response")
        references(factor["source_ids"], evidence)
        lower, upper = num(factor["minimum"]), num(factor["maximum"])
        if lower > upper:
            raise ValueError("Inverted bounds")
        base = [num(v, lower, upper) for v in rows(factor["baseline"], 120)]
        if len(base) != horizon or factor["response"] == "relative" and min(base) <= 0:
            raise ValueError("Aligned baseline, positive for relative responses, required")
        baselines[identity], bounds[identity] = base, (lower, upper)
    mappings = []
    seen = set()
    mapped = set()
    for mapping in rows(request["mappings"], 1000, empty=True):
        obj(mapping, ["driver", "factor", "coefficient", "lag", "source_ids"])
        driver, factor = mapping["driver"], mapping["factor"]
        if driver not in drivers or factor not in factors or (driver, factor) in seen:
            raise ValueError("Unique known driver/factor mapping required")
        seen.add((driver, factor))
        mapped.add(driver)
        references(mapping["source_ids"], evidence)
        mappings.append(
            (driver, factor, num(mapping["coefficient"]), integer(mapping["lag"], 0, horizon - 1))
        )
    scenarios = identified(request["scenarios"], 100)
    scales = [num(v, 0, 10) for v in rows(request["scales"], 20)]
    if len(scales) != len(set(scales)):
        raise ValueError("Unique scales required")
    if (
        len(scenarios) * len(scales) * horizon * len(factors) > 50000
        or len(scenarios) * len(scales) * horizon * max(1, len(mappings)) > 1000000
    ):
        raise ValueError("Scenario work budget exceeded")
    output = []
    for identity, scenario in sorted(scenarios.items()):
        obj(scenario, ["id", "kind", "description", "source_ids", "shocks"])
        if scenario["kind"] not in {"historical", "hypothetical"}:
            raise ValueError("Explicit scenario kind required")
        text(scenario["description"], 2000)
        references(scenario["source_ids"], evidence)
        shocks = identified(scenario["shocks"], 100)
        if set(shocks) != set(drivers):
            raise ValueError("Every driver requires an explicit aligned shock path")
        changes = {}
        for driver, shock in shocks.items():
            obj(shock, ["id", "changes"])
            values = [num(v) for v in rows(shock["changes"], 120)]
            if len(values) != horizon or driver not in mapped and any(values):
                raise ValueError("Aligned mapped nonzero driver required")
            changes[driver] = values
        for scale in sorted(scales):
            response = {factor: [Decimal(0)] * horizon for factor in factors}
            contributions = []
            for driver, factor, coefficient, lag in sorted(mappings):
                values = [
                    Decimal(0) if t < lag else changes[driver][t - lag] * coefficient * scale
                    for t in range(horizon)
                ]
                response[factor] = [a + b for a, b in zip(response[factor], values, strict=True)]
                contributions.append(
                    {
                        "driver": driver,
                        "factor": factor,
                        "lag": lag,
                        "response": list(map(str, values)),
                    }
                )
            paths = []
            for factor, definition in sorted(factors.items()):
                base = baselines[factor]
                delta = (
                    response[factor]
                    if definition["response"] == "additive"
                    else [a * b for a, b in zip(base, response[factor], strict=True)]
                )
                stressed = [a + b for a, b in zip(base, delta, strict=True)]
                if any(not bounds[factor][0] <= v <= bounds[factor][1] for v in stressed):
                    raise ValueError("Scenario violates supplied factor bounds; no clipping")
                paths.append(
                    {
                        "id": factor,
                        "unit": definition["unit"],
                        "baseline": list(map(str, base)),
                        "change": list(map(str, delta)),
                        "stressed": list(map(str, stressed)),
                    }
                )
            output.append(
                {
                    "id": identity,
                    "kind": scenario["kind"],
                    "scale": str(scale),
                    "source_ids": scenario["source_ids"],
                    "paths": paths,
                    "contributions": contributions,
                }
            )
    return {
        "model": "lagged-linear-drivers-v1",
        "assumptions_sha256": digest(request),
        "as_of": stamp(as_of),
        "dates": [d.isoformat() for d in dates],
        "scenarios": output,
        "interpretation": "Supplied conditional scenarios; not forecasts or probabilities",
    }
