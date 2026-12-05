"""Vectorized multi-asset causal backtester using Polars + NumPy."""

import math

import numpy as np
import polars as pl


def run_vectorized_backtest(
    prices: dict[str, list[float]],
    target_weights: dict[str, list[float]],
    *,
    cost_bps: float = 2.0,
    borrow_bps_pa: float = 50.0,
    initial_nav: float = 100_000.0,
    periods_per_year: int = 252,
) -> dict:
    """Run a strict 1-bar lagged multi-asset portfolio backtest with turnover/borrow costs."""
    assets = sorted(prices)
    if not assets or set(target_weights) != set(assets) or initial_nav <= 0 or cost_bps < 0:
        raise ValueError("Matching nonempty prices/weights and valid cost/NAV required")
    n_bars = len(prices[assets[0]])
    if n_bars < 5 or any(
        len(prices[a]) != n_bars or len(target_weights[a]) != n_bars for a in assets
    ):
        raise ValueError("Aligned price and weight series of length >= 5 required")

    p_mat = np.column_stack([np.asarray(prices[a], dtype=float) for a in assets])
    w_raw = np.column_stack([np.asarray(target_weights[a], dtype=float) for a in assets])
    if np.any(p_mat <= 0) or not np.all(np.isfinite(p_mat)) or not np.all(np.isfinite(w_raw)):
        raise ValueError("Positive finite prices and finite target weights required")

    # Polars dataframe verification of aligned asset returns
    price_df = pl.DataFrame({a: prices[a] for a in assets})
    ret_df = price_df.select(
        [(pl.col(a) / pl.col(a).shift(1) - 1.0).fill_null(0.0).alias(a) for a in assets]
    )
    r_mat = ret_df.to_numpy()

    # Causal 1-bar lag: target weight decided at t-1 executes for return at t
    w_exec = np.vstack([np.zeros((1, len(assets))), w_raw[:-1]])
    w_prev = np.vstack([np.zeros((1, len(assets))), w_exec[:-1]])
    turnover = np.sum(np.abs(w_exec - w_prev), axis=1)
    short_notional = np.sum(np.clip(-w_exec, 0.0, None), axis=1)
    tc = turnover * (cost_bps * 1e-4)
    borrow = short_notional * (borrow_bps_pa * 1e-4 / periods_per_year)
    port_ret = np.sum(w_exec * r_mat, axis=1) - tc - borrow

    equity = initial_nav * np.cumprod(1.0 + port_ret)
    active_ret = port_ret[1:]
    mean_r = float(np.mean(active_ret))
    std_r = float(np.std(active_ret, ddof=1)) if len(active_ret) > 1 else 0.0
    downside = active_ret[active_ret < 0.0]
    down_std = float(np.sqrt(np.mean(downside**2))) if len(downside) > 0 else 0.0
    sharpe = (mean_r / std_r) * math.sqrt(periods_per_year) if std_r > 1e-12 else 0.0
    sortino = (mean_r / down_std) * math.sqrt(periods_per_year) if down_std > 1e-12 else 0.0

    peaks = np.maximum.accumulate(equity)
    drawdowns = (peaks - equity) / np.maximum(peaks, 1e-12)
    max_dd = float(np.max(drawdowns))
    total_return = float(equity[-1] / initial_nav - 1.0)
    ann_return = (1.0 + total_return) ** (periods_per_year / max(1, n_bars - 1)) - 1.0
    calmar = ann_return / max_dd if max_dd > 1e-12 else 0.0

    return {
        "mode": "vectorized",
        "assets": assets,
        "bars": n_bars,
        "final_nav": float(equity[-1]),
        "total_return": total_return,
        "annualized_return": float(ann_return),
        "sharpe": float(sharpe),
        "sortino": float(sortino),
        "calmar": float(calmar),
        "max_drawdown": max_dd,
        "avg_daily_turnover": float(np.mean(turnover[1:])),
        "equity_curve": [float(v) for v in equity],
    }
