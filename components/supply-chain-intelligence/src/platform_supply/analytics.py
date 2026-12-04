"""NetworkX supply-chain chokepoint detection, HHI supplier concentration, and disruption impact."""

import networkx as nx


def analyze_supply_network(
    companies: list[str],
    links: list[dict],
    *,
    source: str,
) -> dict:
    """Compute HHI concentration, articulation chokepoints, and transitive disruption exposure."""
    g = nx.DiGraph()
    for c in companies:
        g.add_node(c)
    for link in links:
        g.add_edge(
            link["supplier"],
            link["customer"],
            weight=float(link["input_share"]),
            link_id=link["id"],
        )

    # Supplier concentration HHI per customer (sum of squared input shares)
    hhi_by_customer = {}
    for node in companies:
        in_weights = [float(data["weight"]) for _, _, data in g.in_edges(node, data=True)]
        hhi_by_customer[node] = float(sum(w * w for w in in_weights))

    betweenness = nx.betweenness_centrality(g, weight=None)
    chokepoints = sorted(nx.articulation_points(g.to_undirected()))

    # Transitive supply exposure from `source` along weighted DAG/simple paths
    downstream_exposure = {c: 0.0 for c in companies}
    for target in companies:
        if target == source:
            continue
        total = 0.0
        for path in nx.all_simple_paths(g, source=source, target=target, cutoff=6):
            prod = 1.0
            for u, v in zip(path, path[1:], strict=False):
                prod *= float(g[u][v]["weight"])
            total += prod
        downstream_exposure[target] = float(min(1.0, total))

    return {
        "source": source,
        "nodes": g.number_of_nodes(),
        "edges": g.number_of_edges(),
        "chokepoints": chokepoints,
        "betweenness": {k: float(v) for k, v in betweenness.items()},
        "supplier_hhi": hhi_by_customer,
        "downstream_exposure": downstream_exposure,
    }
