"""Multi-objective strategy parameter optimization under turnover and drawdown constraints."""

import numpy as np
from scipy.optimize import minimize


def optimize_strategy_parameters(
    returns: list[float],
    signal: list[float],
    *,
    cost_bps: float = 1.0,
    max_leverage: float = 1.0,
) -> dict:
    """Optimize signal threshold and scaling weight to maximize net Sharpe minus turnover penalty."""
    r = np.asarray(returns, dtype=float)
    s = np.asarray(signal, dtype=float)
    if len(r) < 20 or len(r) != len(s) or max_leverage <= 0 or cost_bps < 0:
        raise ValueError("Aligned returns/signal (>=20) and valid constraints required")

    def simulate(threshold: float, scale: float) -> dict:
        raw_pos = np.where(
            np.abs(s) >= threshold, np.clip(s * scale, -max_leverage, max_leverage), 0.0
        )
        # Causal 1-period lag: position decided at t-1 earns return at t
        pos = np.concatenate([[0.0], raw_pos[:-1]])
        turnover = np.abs(np.diff(np.concatenate([[0.0], pos])))
        net = pos * r - turnover * (cost_bps * 1e-4)
        mean_r = float(np.mean(net))
        std_r = float(np.std(net, ddof=1))
        sharpe = (mean_r / std_r) * np.sqrt(252.0) if std_r > 1e-12 else 0.0
        cum = np.cumprod(1.0 + net)
        peak = np.maximum.accumulate(cum)
        max_dd = float(np.max((peak - cum) / np.maximum(peak, 1e-12)))
        return {
            "sharpe": float(sharpe),
            "total_return": float(cum[-1] - 1.0),
            "avg_turnover": float(np.mean(turnover)),
            "max_drawdown": max_dd,
        }

    def objective(params):
        threshold, scale = float(params[0]), float(params[1])
        stats = simulate(threshold, scale)
        # Penalize negative sharpe + excessive drawdown (> 15%)
        dd_pen = max(0.0, stats["max_drawdown"] - 0.15) * 10.0
        return -stats["sharpe"] + dd_pen

    res = minimize(
        objective,
        x0=np.array([0.1, 1.0]),
        bounds=[(0.0, float(np.max(np.abs(s)))), (0.05, max_leverage * 2.0)],
        method="L-BFGS-B",
    )
    opt_thresh, opt_scale = [float(v) for v in res.x]
    metrics = simulate(opt_thresh, opt_scale)
    return {
        "mode": "optimize",
        "optimal_params": {"threshold": opt_thresh, "scale": opt_scale},
        "metrics": metrics,
        "converged": bool(res.success),
    }
