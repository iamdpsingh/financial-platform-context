"""Black-Litterman, Hierarchical Risk Parity (HRP), CVaR convex optimization (cvxpy), and Ledoit-Wolf."""

import cvxpy as cp
import numpy as np
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform
from sklearn.covariance import LedoitWolf


def ledoit_wolf_covariance(returns: list[list[float]], assets: list[str]) -> dict:
    """Estimate shrunk PSD covariance matrix using Ledoit-Wolf."""
    mat = np.asarray(returns, dtype=float)
    if mat.ndim != 2 or mat.shape[0] < 5 or mat.shape[1] != len(assets):
        raise ValueError("Aligned 2D return matrix (>=5 rows) required for Ledoit-Wolf")
    lw = LedoitWolf().fit(mat)
    return {
        "mode": "ledoit_wolf",
        "assets": assets,
        "shrinkage": float(lw.shrinkage_),
        "covariance": lw.covariance_.tolist(),
    }


def black_litterman_posterior(
    assets: list[str],
    covariance: list[list[float]],
    market_weights: list[float],
    pick_matrix: list[list[float]],
    view_returns: list[float],
    *,
    risk_aversion: float = 2.5,
    tau: float = 0.05,
    view_confidences: list[float] | None = None,
) -> dict:
    """Compute Black-Litterman posterior expected returns and covariance matrix."""
    n = len(assets)
    sigma = np.asarray(covariance, dtype=float)
    w_mkt = np.asarray(market_weights, dtype=float)
    p = np.asarray(pick_matrix, dtype=float)
    q = np.asarray(view_returns, dtype=float)
    if sigma.shape != (n, n) or len(w_mkt) != n or p.shape[1] != n or len(q) != p.shape[0]:
        raise ValueError("Incompatible Black-Litterman matrix dimensions")
    if tau <= 0 or risk_aversion <= 0:
        raise ValueError("Positive tau and risk_aversion required")

    pi = risk_aversion * (sigma @ w_mkt)
    tau_sigma = tau * sigma
    if view_confidences is not None:
        if len(view_confidences) != len(q):
            raise ValueError("view_confidences length must match views")
        omega = np.diag(
            [
                max(1e-8, (1.0 - float(c)) / max(float(c), 1e-4)) * float(p[i] @ tau_sigma @ p[i])
                for i, c in enumerate(view_confidences)
            ]
        )
    else:
        omega = np.diag(np.maximum(np.diag(p @ tau_sigma @ p.T), 1e-8))

    tau_inv = np.linalg.inv(tau_sigma)
    omega_inv = np.linalg.inv(omega)
    post_prec = tau_inv + p.T @ omega_inv @ p
    post_cov_mu = np.linalg.inv(post_prec)
    post_mu = post_cov_mu @ (tau_inv @ pi + p.T @ omega_inv @ q)
    post_sigma = sigma + post_cov_mu

    # Optimal unconstrained-budget long-only weights under posterior moments via cvxpy
    w = cp.Variable(n)
    prob = cp.Problem(
        cp.Maximize(post_mu @ w - 0.5 * risk_aversion * cp.quad_form(w, cp.psd_wrap(post_sigma))),
        [cp.sum(w) == 1.0, w >= 0.0],
    )
    prob.solve()
    if prob.status not in {cp.OPTIMAL, cp.OPTIMAL_INACCURATE}:
        raise ValueError("Black-Litterman portfolio optimization failed")
    weights = np.clip(np.asarray(w.value, dtype=float), 0.0, 1.0)
    weights /= float(np.sum(weights))
    return {
        "mode": "black_litterman",
        "assets": assets,
        "implied_prior_returns": pi.tolist(),
        "posterior_returns": post_mu.tolist(),
        "posterior_covariance": post_sigma.tolist(),
        "weights": {a: float(weights[i]) for i, a in enumerate(assets)},
    }


def hierarchical_risk_parity(covariance: list[list[float]], assets: list[str]) -> dict:
    """Lopez de Prado (2016) Hierarchical Risk Parity (HRP) allocation."""
    n = len(assets)
    cov = np.asarray(covariance, dtype=float)
    if cov.shape != (n, n) or n < 2:
        raise ValueError("Square covariance matrix (>= 2 assets) required for HRP")
    stds = np.sqrt(np.maximum(np.diag(cov), 1e-12))
    corr = np.clip(cov / np.outer(stds, stds), -1.0, 1.0)
    np.fill_diagonal(corr, 1.0)
    dist = np.sqrt(np.maximum(0.5 * (1.0 - corr), 0.0))
    condensed = squareform(dist, checks=False)
    link = linkage(condensed, method="single")
    order = leaves_list(link).tolist()

    def cluster_var(indices: list[int]) -> float:
        sub = cov[np.ix_(indices, indices)]
        inv_diag = 1.0 / np.maximum(np.diag(sub), 1e-12)
        w = inv_diag / np.sum(inv_diag)
        return float(w @ sub @ w)

    weights = np.ones(n, dtype=float)
    clusters = [order]
    while clusters:
        next_clusters = []
        for cl in clusters:
            if len(cl) <= 1:
                continue
            mid = len(cl) // 2
            left, right = cl[:mid], cl[mid:]
            v_l = cluster_var(left)
            v_r = cluster_var(right)
            alpha = 1.0 - v_l / max(v_l + v_r, 1e-12)
            weights[left] *= alpha
            weights[right] *= 1.0 - alpha
            next_clusters.extend([left, right])
        clusters = next_clusters

    weights /= float(np.sum(weights))
    return {
        "mode": "hrp",
        "assets": assets,
        "seriated_order": [assets[i] for i in order],
        "weights": {a: float(weights[i]) for i, a in enumerate(assets)},
    }


def cvar_convex_optimize(
    scenarios: list[list[float]],
    assets: list[str],
    *,
    confidence: float = 0.95,
    min_weight: float = 0.0,
    max_weight: float = 1.0,
    target_return: float | None = None,
) -> dict:
    """Rockafellar-Uryasev convex Conditional Value-at-Risk (CVaR) portfolio optimization via cvxpy."""
    r = np.asarray(scenarios, dtype=float)
    s_count, n = r.shape
    if s_count < 10 or n != len(assets) or not 0.5 < confidence < 1.0:
        raise ValueError("Valid scenario matrix (>=10 rows) and confidence in (0.5, 1) required")

    w = cp.Variable(n)
    zeta = cp.Variable()
    u = cp.Variable(s_count, nonneg=True)
    losses = -r @ w
    cvar = zeta + (1.0 / ((1.0 - confidence) * s_count)) * cp.sum(u)
    constraints = [
        cp.sum(w) == 1.0,
        w >= min_weight,
        w <= max_weight,
        u >= losses - zeta,
    ]
    if target_return is not None:
        mean_r = np.mean(r, axis=0)
        constraints.append(mean_r @ w >= target_return)

    prob = cp.Problem(cp.Minimize(cvar), constraints)
    prob.solve()
    if prob.status not in {cp.OPTIMAL, cp.OPTIMAL_INACCURATE}:
        raise ValueError("CVaR optimization infeasible")

    w_val = np.asarray(w.value, dtype=float)
    port_losses = -(r @ w_val)
    return {
        "mode": "cvar",
        "confidence": float(confidence),
        "var": float(zeta.value),
        "cvar": float(cvar.value),
        "expected_return": float(np.mean(-port_losses)),
        "weights": {a: float(w_val[i]) for i, a in enumerate(assets)},
    }
