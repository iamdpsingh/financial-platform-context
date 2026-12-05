"""Heterogeneous multi-agent digital twin (value, momentum, noise) with stylized-fact diagnostics."""

import numpy as np


def simulate_heterogeneous_market(
    *,
    seed: int = 42,
    steps: int = 200,
    initial_price: float = 100.0,
    n_value: int = 5,
    n_momentum: int = 5,
    n_noise: int = 5,
    impact_lambda: float = 0.002,
    fundamental_vol: float = 0.005,
    noise_sigma: float = 0.4,
) -> dict:
    """Simulate interacting fundamental-value, momentum, and noise traders with stylized facts."""
    if steps < 30 or initial_price <= 0 or impact_lambda <= 0:
        raise ValueError("At least 30 steps, positive initial_price, and positive impact required")
    rng = np.random.default_rng(seed)

    prices = [float(initial_price)]
    fundamentals = [float(initial_price)]
    ema_fast = float(initial_price)
    ema_slow = float(initial_price)

    for _ in range(steps):
        p_t = prices[-1]
        f_t = fundamentals[-1] * float(np.exp(rng.normal(0.0, fundamental_vol)))
        fundamentals.append(f_t)

        # Fundamental value demand: proportional to log(F / P)
        val_flow = float(n_value) * 2.0 * np.log(f_t / p_t)
        # Momentum trend-follower demand: proportional to fast/slow EMA spread
        mom_flow = float(n_momentum) * 1.5 * ((ema_fast - ema_slow) / max(ema_slow, 1e-6))
        # Noise trader order flow
        noise_flow = float(np.sum(rng.normal(0.0, noise_sigma, size=max(1, n_noise))))

        net_flow = val_flow + mom_flow + noise_flow
        ret = impact_lambda * net_flow + float(rng.normal(0.0, 0.001))
        ret = float(np.clip(ret, -0.25, 0.25))
        p_next = p_t * float(np.exp(ret))
        prices.append(p_next)

        ema_fast = 0.3 * p_next + 0.7 * ema_fast
        ema_slow = 0.08 * p_next + 0.92 * ema_slow

    r_arr = np.diff(np.log(np.asarray(prices, dtype=float)))
    mu = float(np.mean(r_arr))
    sd = float(np.std(r_arr, ddof=1))
    z = (r_arr - mu) / max(sd, 1e-12)
    excess_kurtosis = float(np.mean(z**4) - 3.0)
    ret_acf1 = float(np.corrcoef(r_arr[:-1], r_arr[1:])[0, 1]) if np.std(r_arr[:-1]) > 0 else 0.0
    abs_r = np.abs(r_arr)
    vol_cluster_acf1 = (
        float(np.corrcoef(abs_r[:-1], abs_r[1:])[0, 1]) if np.std(abs_r[:-1]) > 0 else 0.0
    )

    return {
        "mode": "heterogeneous",
        "steps": steps,
        "initial_price": float(initial_price),
        "final_price": float(prices[-1]),
        "final_fundamental": float(fundamentals[-1]),
        "stylized_facts": {
            "mean_log_return": mu,
            "volatility_per_step": sd,
            "excess_kurtosis": excess_kurtosis,
            "return_acf_lag1": ret_acf1,
            "abs_return_acf_lag1": vol_cluster_acf1,
        },
        "prices": [float(v) for v in prices],
    }
