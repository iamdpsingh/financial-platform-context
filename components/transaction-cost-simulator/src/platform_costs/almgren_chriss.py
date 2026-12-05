"""Almgren-Chriss (2001) optimal execution trajectory minimizing implementation shortfall + risk."""

import math

import numpy as np


def optimal_execution_schedule(
    total_shares: float,
    horizon_steps: int,
    *,
    volatility: float,
    eta_temp: float,
    gamma_perm: float,
    risk_aversion: float,
    tau: float = 1.0,
) -> dict:
    """Compute Almgren-Chriss deterministic trajectory and compare vs naive TWAP."""
    if (
        total_shares <= 0
        or horizon_steps < 2
        or volatility <= 0
        or eta_temp <= 0
        or gamma_perm < 0
        or risk_aversion < 0
        or tau <= 0
    ):
        raise ValueError("Positive total_shares, >=2 steps, positive volatility/eta required")

    t_total = horizon_steps * tau
    eta_tilde = eta_temp - 0.5 * gamma_perm * tau
    if eta_tilde <= 0:
        raise ValueError("Temporary impact eta must exceed 0.5 * gamma_perm * tau")

    if risk_aversion == 0:
        # Risk-neutral optimal schedule is TWAP
        holdings = np.linspace(total_shares, 0.0, horizon_steps + 1)
    else:
        kappa_sq = (risk_aversion * (volatility**2)) / eta_tilde
        kappa = math.sqrt(kappa_sq)
        if kappa * t_total > 50.0:
            # Front-loaded exponential decay when kappa*T is very large
            t_grid = np.arange(horizon_steps + 1, dtype=float) * tau
            holdings = total_shares * np.exp(-kappa * t_grid)
            holdings[-1] = 0.0
        else:
            t_grid = np.arange(horizon_steps + 1, dtype=float) * tau
            holdings = (
                total_shares * np.sinh(kappa * (t_total - t_grid)) / math.sinh(kappa * t_total)
            )

    trades = -np.diff(holdings)

    def metrics(x_vec: np.ndarray, n_vec: np.ndarray) -> tuple[float, float]:
        perm = 0.5 * gamma_perm * (total_shares**2)
        temp = eta_tilde * float(np.sum((n_vec**2) / tau))
        exp_is = perm + temp
        var_is = (volatility**2) * tau * float(np.sum(x_vec[1:] ** 2))
        return float(exp_is), float(var_is)

    opt_exp, opt_var = metrics(holdings, trades)
    twap_holdings = np.linspace(total_shares, 0.0, horizon_steps + 1)
    twap_trades = -np.diff(twap_holdings)
    twap_exp, twap_var = metrics(twap_holdings, twap_trades)

    return {
        "mode": "almgren_chriss",
        "horizon_steps": horizon_steps,
        "holdings_trajectory": [float(v) for v in holdings],
        "trade_schedule": [float(v) for v in trades],
        "expected_shortfall": opt_exp,
        "shortfall_variance": opt_var,
        "shortfall_std": math.sqrt(max(0.0, opt_var)),
        "twap_expected_shortfall": twap_exp,
        "twap_shortfall_variance": twap_var,
    }
