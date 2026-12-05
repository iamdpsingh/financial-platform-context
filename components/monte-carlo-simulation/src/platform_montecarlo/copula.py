"""Student-t Copula multi-asset Monte Carlo and Merton jump-diffusion tail simulation."""

import math

import numpy as np
from scipy.stats import norm
from scipy.stats import t as student_t


def student_t_copula_simulation(
    *,
    seed: int,
    paths: int,
    means: list[float],
    stds: list[float],
    correlation: list[list[float]],
    weights: list[float],
    nav: float,
    df: float = 5.0,
    confidence: float = 0.99,
) -> dict:
    """Simulate correlated multi-asset returns using a Student-t copula (symmetric tail dependence)."""
    n = len(means)
    corr = np.asarray(correlation, dtype=float)
    mu = np.asarray(means, dtype=float)
    sd = np.asarray(stds, dtype=float)
    w = np.asarray(weights, dtype=float)
    if paths < 10 or df <= 2.0 or nav <= 0 or corr.shape != (n, n) or len(sd) != n or len(w) != n:
        raise ValueError("Invalid Student-t copula simulation parameters")
    chol = np.linalg.cholesky(corr)
    rng = np.random.default_rng(seed)

    z = rng.standard_normal((paths, n)) @ chol.T
    chi2 = rng.chisquare(df, size=(paths, 1))
    t_samples = z / np.sqrt(chi2 / df)
    # Transform Student-t copula uniforms -> Gaussian-scaled or Student-t marginals with exact std
    u = student_t.cdf(t_samples, df=df)
    scale_t = math.sqrt((df - 2.0) / df)
    asset_returns = mu + sd * (student_t.ppf(np.clip(u, 1e-6, 1.0 - 1e-6), df=df) * scale_t)
    pnl = (asset_returns @ w) * nav

    losses = np.sort(-pnl)
    var_idx = min(paths - 1, max(0, int(math.ceil(confidence * paths) - 1)))
    var_val = float(losses[var_idx])
    tail = losses[losses >= var_val]
    es_val = float(np.mean(tail))

    # Theoretical bivariate upper/lower tail dependence lambda = 2 * t_{df+1}(-sqrt((df+1)*(1-rho)/(1+rho)))
    tail_dep = {}
    for i in range(n):
        for j in range(i + 1, n):
            rho = float(np.clip(corr[i, j], -0.999, 0.999))
            arg = -math.sqrt((df + 1.0) * (1.0 - rho) / (1.0 + rho))
            tail_dep[f"{i}-{j}"] = float(2.0 * student_t.cdf(arg, df=df + 1.0))

    return {
        "mode": "t_copula",
        "df": float(df),
        "paths": int(paths),
        "confidence": float(confidence),
        "mean_pnl": float(np.mean(pnl)),
        "std_pnl": float(np.std(pnl, ddof=1)),
        "var": var_val,
        "expected_shortfall": es_val,
        "tail_dependence": tail_dep,
    }


def jump_diffusion_simulation(
    *,
    seed: int,
    paths: int,
    spot: float,
    maturity: float,
    rate: float,
    volatility: float,
    jump_intensity: float,
    jump_mean: float,
    jump_std: float,
    steps: int = 20,
) -> dict:
    """Simulate Merton (1976) jump-diffusion terminal price distribution."""
    if (
        spot <= 0
        or maturity <= 0
        or volatility <= 0
        or jump_intensity < 0
        or jump_std < 0
        or paths < 10
    ):
        raise ValueError("Invalid Merton jump-diffusion parameters")
    rng = np.random.default_rng(seed)
    dt = maturity / steps
    kappa_j = math.exp(jump_mean + 0.5 * jump_std * jump_std) - 1.0
    drift = (rate - jump_intensity * kappa_j - 0.5 * volatility * volatility) * dt
    vol_dt = volatility * math.sqrt(dt)

    log_s = np.full(paths, math.log(spot), dtype=float)
    for _ in range(steps):
        z = rng.standard_normal(paths)
        n_jumps = rng.poisson(jump_intensity * dt, size=paths)
        j_sum = np.where(
            n_jumps > 0,
            n_jumps * jump_mean
            + np.sqrt(np.maximum(n_jumps, 0)) * jump_std * rng.standard_normal(paths),
            0.0,
        )
        log_s += drift + vol_dt * z + j_sum

    terminal = np.exp(log_s)
    ret = (terminal / spot) - 1.0
    losses = np.sort(-ret * spot)
    var99 = float(losses[int(math.ceil(0.99 * paths) - 1)])
    es99 = float(np.mean(losses[losses >= var99]))
    _ = norm  # keep scipy.stats import clean
    return {
        "mode": "jump_diffusion",
        "paths": int(paths),
        "mean_terminal": float(np.mean(terminal)),
        "std_terminal": float(np.std(terminal, ddof=1)),
        "var_99_loss": var99,
        "es_99_loss": es99,
    }
