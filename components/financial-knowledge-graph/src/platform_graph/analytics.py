"""NetworkX centrality, community detection, and shortest influence paths over temporal graphs."""

import networkx as nx


def analyze_graph_metrics(
    entities: dict[str, dict],
    edges: list[dict],
    *,
    include_disputed: bool = False,
    start: str | None = None,
    target: str | None = None,
) -> dict:
    """Compute PageRank, betweenness centrality, communities, and shortest paths on temporal graph."""
    g = nx.DiGraph()
    for eid, meta in entities.items():
        g.add_node(eid, kind=meta["kind"], name=meta["name"])
    for edge in edges:
        if not include_disputed and edge["stance"] == "disputed":
            continue
        g.add_edge(
            edge["source"],
            edge["target"],
            relation=edge["relation"],
            stance=edge["stance"],
            edge_id=edge["id"],
        )

    if g.number_of_nodes() == 0:
        return {
            "nodes": 0,
            "edges": 0,
            "pagerank": {},
            "betweenness": {},
            "communities": [],
            "shortest_path": None,
        }

    pagerank = (
        nx.pagerank(g, alpha=0.85)
        if g.number_of_edges() > 0
        else {n: 1.0 / g.number_of_nodes() for n in g.nodes}
    )
    betweenness = nx.betweenness_centrality(g)
    undirected = g.to_undirected()
    if undirected.number_of_edges() > 0:
        comms = [sorted(c) for c in nx.community.greedy_modularity_communities(undirected)]
    else:
        comms = [[n] for n in sorted(undirected.nodes)]

    shortest = None
    if start and target:
        if start not in g or target not in g:
            raise ValueError("Unknown start or target entity for graph analytics")
        try:
            shortest = nx.shortest_path(g, source=start, target=target)
        except nx.NetworkXNoPath:
            shortest = None

    top_pagerank = sorted(
        [{"entity_id": k, "score": float(v)} for k, v in pagerank.items()],
        key=lambda x: (-x["score"], x["entity_id"]),
    )
    return {
        "nodes": g.number_of_nodes(),
        "edges": g.number_of_edges(),
        "pagerank": {k: float(v) for k, v in pagerank.items()},
        "betweenness": {k: float(v) for k, v in betweenness.items()},
        "top_entities": top_pagerank[:10],
        "communities": comms,
        "shortest_path": shortest,
    }
