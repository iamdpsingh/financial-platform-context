"""Extreme Value Theory (GPD Peaks-Over-Threshold), Cornish-Fisher VaR, and Liquidity-Adjusted VaR."""

import math

import numpy as np
from scipy.stats import genpareto, kurtosis, norm, skew


def evt_pot_var_es(
    losses: list[float],
    *,
    threshold_quantile: float = 0.85,
    confidence: float = 0.99,
) -> dict:
    """Fit Generalized Pareto Distribution (GPD) to tail exceedances above threshold quantile."""
    x = np.asarray(losses, dtype=float)
    if len(x) < 40 or not 0.5 < threshold_quantile < confidence < 1.0:
        raise ValueError("At least 40 losses and threshold_quantile < confidence < 1 required")
    u = float(np.quantile(x, threshold_quantile))
    exceedances = x[x > u] - u
    if len(exceedances) < 5:
        raise ValueError("Insufficient tail exceedances above EVT threshold")
    n_total = len(x)
    n_u = len(exceedances)
    xi, _, beta = genpareto.fit(exceedances, floc=0.0)
    xi, beta = float(xi), float(beta)
    if xi >= 1.0 or beta <= 0.0:
        raise ValueError("Fitted GPD tail shape >= 1 has infinite mean")

    p_tail = (1.0 - confidence) / (n_u / n_total)
    if abs(xi) < 1e-6:
        evt_var = u - beta * math.log(p_tail)
        evt_es = evt_var + beta
    else:
        evt_var = u + (beta / xi) * ((p_tail ** (-xi)) - 1.0)
        evt_es = (evt_var + beta - xi * u) / (1.0 - xi)

    return {
        "mode": "evt",
        "confidence": float(confidence),
        "threshold_u": u,
        "exceedances": int(n_u),
        "shape_xi": xi,
        "scale_beta": beta,
        "evt_var": float(evt_var),
        "evt_es": float(evt_es),
    }


def cornish_fisher_var(
    returns: list[float],
    *,
    confidence: float = 0.99,
    nav: float = 1.0,
) -> dict:
    """Compute Cornish-Fisher skewness/kurtosis-adjusted Value-at-Risk."""
    r = np.asarray(returns, dtype=float)
    if len(r) < 20 or not 0.5 < confidence < 1.0 or nav <= 0:
        raise ValueError("At least 20 returns, confidence in (0.5, 1), and positive NAV required")
    mu = float(np.mean(r))
    sigma = float(np.std(r, ddof=1))
    s = float(skew(r, bias=False))
    k = float(kurtosis(r, fisher=True, bias=False))
    z = float(norm.ppf(1.0 - confidence))
    z_cf = (
        z
        + (z * z - 1.0) * s / 6.0
        + (z**3 - 3.0 * z) * k / 24.0
        - (2.0 * (z**3) - 5.0 * z) * (s * s) / 36.0
    )
    cf_var = max(0.0, -(mu + z_cf * sigma) * nav)
    gaussian_var = max(0.0, -(mu + z * sigma) * nav)
    return {
        "mode": "cornish_fisher",
        "confidence": float(confidence),
        "skewness": s,
        "excess_kurtosis": k,
        "gaussian_var": float(gaussian_var),
        "cornish_fisher_var": float(cf_var),
    }


def liquidity_adjusted_var(
    base_var: float,
    *,
    positions: list[dict],
    holding_days: float = 1.0,
) -> dict:
    """Compute Liquidity-Adjusted VaR combining scaled market VaR and half-spread liquidation cost."""
    if base_var < 0 or holding_days <= 0 or not positions:
        raise ValueError("Non-negative base_var, positive holding_days, and positions required")
    spread_cost = 0.0
    for p in positions:
        notional = abs(float(p["notional"]))
        spread_bps = float(p["spread_bps"])
        spread_std_bps = float(p.get("spread_std_bps", 0.0))
        if spread_bps < 0 or spread_std_bps < 0:
            raise ValueError("Non-negative spread metrics required")
        # 99% exogenous spread component: 0.5 * notional * (mean_spread + 2.326 * spread_vol)
        spread_cost += 0.5 * notional * (spread_bps + 2.326 * spread_std_bps) * 1e-4
    scaled_var = base_var * math.sqrt(holding_days)
    return {
        "mode": "lvar",
        "scaled_market_var": float(scaled_var),
        "liquidity_spread_cost": float(spread_cost),
        "lvar": float(scaled_var + spread_cost),
    }
