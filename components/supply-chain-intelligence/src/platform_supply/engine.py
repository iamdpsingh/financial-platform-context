"""Evidence-qualified supplier→customer exposure paths with explicit coverage."""

from .analytics import analyze_supply_network
from .common import integer, num, obj, precision, rows, stamp, text


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("mode") == "network_analytics":
        known = stamp(request["known_at"])
        effective = stamp(request["effective_at"])
        companies = [text(c) for c in rows(request["companies"], maximum=500)]
        if len(set(companies)) != len(companies) or request["source"] not in companies:
            raise ValueError("Unique known company IDs required")
        active = [
            link
            for link in rows(request["links"], maximum=3000, empty=True)
            if stamp(link["available_at"]) <= known
            and stamp(link["valid_from"]) <= effective
            and (link["valid_to"] is None or effective < stamp(link["valid_to"]))
        ]
        return analyze_supply_network(companies, active, source=request["source"])

    obj(request, ["companies", "links", "source", "known_at", "effective_at", "max_depth"])
    companies = [text(c) for c in rows(request["companies"], maximum=500)]
    if len(set(companies)) != len(companies) or request["source"] not in companies:
        raise ValueError("Unique known company IDs required")
    known = stamp(request["known_at"])
    effective = stamp(request["effective_at"])
    depth = integer(request["max_depth"], 1, 6)
    links = []
    ids = set()
    incoming = {c: num("0") for c in companies}
    for link in rows(request["links"], maximum=3000, empty=True):
        obj(
            link,
            [
                "id",
                "supplier",
                "customer",
                "input_share",
                "valid_from",
                "valid_to",
                "available_at",
                "citation",
            ],
        )
        identity = text(link["id"])
        share = num(link["input_share"], minimum=0, maximum=1)
        start = stamp(link["valid_from"])
        end = None if link["valid_to"] is None else stamp(link["valid_to"])
        available = stamp(link["available_at"])
        text(link["citation"], 2048)
        if (
            identity in ids
            or link["supplier"] not in companies
            or link["customer"] not in companies
            or link["supplier"] == link["customer"]
            or end is not None
            and end <= start
        ):
            raise ValueError("Invalid supply relationship")
        ids.add(identity)
        if available > known or start > effective or end is not None and effective >= end:
            continue
        incoming[link["customer"]] += share
        links.append(link)
    if any(total > 1 for total in incoming.values()):
        raise ValueError("Supplier input shares exceed customer total")
    paths = []
    stack = [(request["source"], num("1"), [], {request["source"]})]
    explored = 0
    cycle_edges = []
    while stack:
        current, exposure, path, visited = stack.pop()
        explored += 1
        if explored > 10000:
            raise ValueError("Supply exploration bound exceeded")
        if len(path) >= depth:
            continue
        for link in links:
            if link["supplier"] != current:
                continue
            if link["customer"] in visited:
                cycle_edges.append(link["id"])
                continue
            weight = exposure * num(link["input_share"])
            new = path + [link]
            paths.append(
                {
                    "target": link["customer"],
                    "path": [e["id"] for e in new],
                    "path_exposure": str(weight),
                    "citations": [e["citation"] for e in new],
                }
            )
            stack.append((link["customer"], weight, new, visited | {link["customer"]}))
    return {
        "source": request["source"],
        "paths": paths,
        "unmapped_input_share": {c: str(1 - share) for c, share in incoming.items()},
        "cycle_edges_not_followed": sorted(set(cycle_edges)),
        "limitation": "products describe supplied input-share paths; overlapping paths are not added into a claimed total causal loss",
    }
