"""Spectral radius, Leontief/Katz contagion multipliers, and NetworkX systemic centrality."""

import networkx as nx
import numpy as np


def spectral_contagion_analysis(
    countries: list[str],
    links: list[dict],
    shock: dict[str, str | float],
    *,
    damping: float,
) -> dict:
    """Compute Leontief inverse (I - d * W^T)^(-1) steady-state shock multipliers and spectral radius."""
    if not 0.0 <= damping < 1.0:
        raise ValueError("Damping factor must lie in [0, 1)")
    n = len(countries)
    idx = {c: i for i, c in enumerate(countries)}
    w_mat = np.zeros((n, n), dtype=float)
    g = nx.DiGraph()
    for c in countries:
        g.add_node(c)
    for link in links:
        u, v = link["from"], link["to"]
        wt = float(link["weight"])
        if u not in idx or v not in idx or wt < 0 or wt > 1:
            raise ValueError("Invalid country link")
        w_mat[idx[u], idx[v]] = wt
        g.add_edge(u, v, weight=wt)

    if np.any(w_mat.sum(axis=1) > 1.0 + 1e-12):
        raise ValueError("Outgoing allocation exceeds one")

    eigvals = np.linalg.eigvals(damping * w_mat)
    spectral_radius = float(np.max(np.abs(eigvals))) if n > 0 else 0.0
    if spectral_radius >= 1.0:
        raise ValueError("Contagion operator spectral radius >= 1; non-convergent")

    # Steady-state cumulative exposure E = (I - d * W^T)^(-1) * s_0
    s0 = np.array([float(shock.get(c, 0.0)) for c in countries], dtype=float)
    leontief = np.linalg.inv(np.eye(n) - damping * w_mat.T)
    total_exposure = leontief @ s0
    pagerank = (
        nx.pagerank(g, alpha=0.85, weight="weight")
        if g.number_of_edges() > 0
        else {c: 1.0 / n for c in countries}
    )

    return {
        "damping": float(damping),
        "spectral_radius": spectral_radius,
        "steady_state_exposure": {c: float(total_exposure[i]) for i, c in enumerate(countries)},
        "systemic_pagerank": {c: float(pagerank[c]) for c in countries},
        "multiplier_matrix": leontief.tolist(),
    }
