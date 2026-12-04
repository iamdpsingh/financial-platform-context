"""Engle-Granger cointegration, Kalman dynamic hedge ratios, and PCA factor decomposition."""

import math

import numpy as np
from sklearn.decomposition import PCA
from statsmodels.tsa.stattools import coint


def engle_granger_cointegration(y: list[float], x: list[float]) -> dict:
    """Test pair cointegration via Engle-Granger and estimate OLS hedge ratio + OU half-life."""
    y_arr = np.asarray(y, dtype=float)
    x_arr = np.asarray(x, dtype=float)
    if len(y_arr) < 20 or len(y_arr) != len(x_arr):
        raise ValueError("Aligned series of length >= 20 required for cointegration")
    t_stat, pvalue, crit = coint(y_arr, x_arr)
    design = np.column_stack([np.ones(len(x_arr)), x_arr])
    alpha, beta = np.linalg.lstsq(design, y_arr, rcond=None)[0]
    spread = y_arr - (alpha + beta * x_arr)
    lag_s = spread[:-1]
    ds = np.diff(spread)
    phi = float(
        np.linalg.lstsq(np.column_stack([np.ones(len(lag_s)), lag_s]), ds, rcond=None)[0][1]
    )
    half_life = float(-math.log(2.0) / phi) if phi < -1e-8 else None
    return {
        "t_statistic": float(t_stat),
        "p_value": float(pvalue),
        "critical_values": {"1%": float(crit[0]), "5%": float(crit[1]), "10%": float(crit[2])},
        "cointegrated_5pct": bool(pvalue < 0.05),
        "alpha": float(alpha),
        "beta": float(beta),
        "half_life_periods": half_life,
        "spread_std": float(np.std(spread, ddof=1)),
    }


def kalman_dynamic_hedge(
    y: list[float],
    x: list[float],
    *,
    delta: float = 1e-4,
    obs_var: float = 1e-3,
) -> dict:
    """Causal 2-state [alpha_t, beta_t] Kalman filter tracking dynamic cross-asset hedge ratios."""
    y_arr = np.asarray(y, dtype=float)
    x_arr = np.asarray(x, dtype=float)
    if len(y_arr) < 5 or len(y_arr) != len(x_arr) or delta <= 0 or obs_var <= 0:
        raise ValueError("Valid aligned series and positive noise parameters required")

    theta = np.zeros(2, dtype=float)
    cov = np.eye(2, dtype=float)
    q_mat = (delta / (1.0 - min(delta, 0.99))) * np.eye(2, dtype=float)

    alphas, betas, innovations = [], [], []
    for yt, xt in zip(y_arr, x_arr, strict=True):
        f_vec = np.array([1.0, xt], dtype=float)
        cov_pred = cov + q_mat
        y_hat = float(f_vec @ theta)
        err = float(yt - y_hat)
        s_var = float(f_vec @ cov_pred @ f_vec + obs_var)
        gain = (cov_pred @ f_vec) / s_var
        theta = theta + gain * err
        cov = cov_pred - np.outer(gain, f_vec) @ cov_pred
        alphas.append(float(theta[0]))
        betas.append(float(theta[1]))
        innovations.append(err)

    return {
        "final_alpha": alphas[-1],
        "final_beta": betas[-1],
        "alphas": alphas,
        "betas": betas,
        "innovations": innovations,
        "innovation_rmse": float(np.sqrt(np.mean(np.square(innovations)))),
    }


def pca_factor_model(
    returns_by_asset: dict[str, list[float]], *, n_components: int | None = None
) -> dict:
    """Fit PCA factor decomposition over standardized asset return columns."""
    names = sorted(returns_by_asset)
    if len(names) < 2:
        raise ValueError("At least 2 assets required for PCA")
    mat = np.column_stack([np.asarray(returns_by_asset[n], dtype=float) for n in names])
    if len(mat) < len(names) + 2:
        raise ValueError("Insufficient return observations for PCA")
    stds = np.std(mat, axis=0, ddof=1)
    if np.any(stds <= 0):
        raise ValueError("Constant asset series cannot be standardized for PCA")
    normed = (mat - np.mean(mat, axis=0)) / stds
    k = n_components if n_components is not None else min(len(names), len(mat))
    if not 1 <= k <= min(len(names), len(mat)):
        raise ValueError("Invalid n_components")
    pca = PCA(n_components=k)
    factors = pca.fit_transform(normed)
    return {
        "assets": names,
        "n_components": k,
        "explained_variance_ratio": [float(v) for v in pca.explained_variance_ratio_],
        "cumulative_variance_ratio": [float(v) for v in np.cumsum(pca.explained_variance_ratio_)],
        "loadings": pca.components_.tolist(),
        "factor_scores": factors.tolist(),
    }
