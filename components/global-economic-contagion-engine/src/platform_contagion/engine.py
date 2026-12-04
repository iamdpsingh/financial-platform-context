"""Finite damped nonnegative loss-mass propagation with conservation accounting."""

from .analytics import spectral_contagion_analysis
from .common import integer, num, obj, precision, rows, text


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("mode") == "spectral":
        countries = [text(c) for c in rows(request["countries"], maximum=100)]
        damping = float(num(request["damping"], minimum=0, maximum=1))
        return spectral_contagion_analysis(
            countries,
            rows(request["links"], maximum=1000, empty=True),
            request["shock"],
            damping=damping,
        )

    obj(request, ["countries", "links", "shock", "damping", "steps", "tolerance"])
    countries = [text(c) for c in rows(request["countries"], maximum=100)]
    damping = num(request["damping"], minimum=0, maximum=1)
    steps = integer(request["steps"], 1, 100)
    tolerance = num(request["tolerance"], minimum=0)
    obj(request["shock"], [], countries)
    if len(set(countries)) != len(countries) or damping >= 1 or tolerance <= 0:
        raise ValueError("Unique countries and convergent explicit parameters required")
    outgoing = {c: [] for c in countries}
    weights = {c: num("0") for c in countries}
    seen = set()
    for link in rows(request["links"], maximum=1000, empty=True):
        obj(link, ["from", "to", "weight", "citation"])
        pair = (link["from"], link["to"])
        weight = num(link["weight"], minimum=0, maximum=1)
        text(link["citation"], 2048)
        if pair in seen or any(c not in countries for c in pair):
            raise ValueError("Unique known country link required")
        seen.add(pair)
        weights[pair[0]] += weight
        outgoing[pair[0]].append((pair[1], weight))
    if any(weight > 1 for weight in weights.values()):
        raise ValueError("Outgoing allocation exceeds one")
    current = {c: num(request["shock"].get(c, "0"), minimum=0) for c in countries}
    initial = sum(current.values(), num("0"))
    exposure = current.copy()
    absorbed = {c: num("0") for c in countries}
    history = []
    for step in range(steps):
        following = {c: num("0") for c in countries}
        for country, mass in current.items():
            absorbed[country] += mass * (1 - damping * weights[country])
            for target, weight in outgoing[country]:
                following[target] += mass * damping * weight
        history.append({"step": step + 1, "remaining": str(sum(following.values(), num("0")))})
        current = following
        for c in countries:
            exposure[c] += current[c]
        if sum(current.values(), num("0")) <= tolerance:
            break
    remaining = sum(current.values(), num("0"))
    absorbed_total = sum(absorbed.values(), num("0"))
    residual = initial - remaining - absorbed_total
    return {
        "initial_mass": str(initial),
        "remaining_mass": str(remaining),
        "absorbed_mass": str(absorbed_total),
        "conservation_residual": str(residual),
        "absorbed_by_country": {c: str(v) for c, v in absorbed.items()},
        "cumulative_walk_exposure": {c: str(v) for c, v in exposure.items()},
        "history": history,
        "converged": remaining <= tolerance,
        "limitation": "explicit hypothetical loss-allocation network; cumulative walk exposure can count repeated visits and is not economic damage or a calibrated causal model",
    }
