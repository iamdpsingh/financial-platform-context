"""Nelson-Siegel / Svensson parametric yield curves, par-bond bootstrapping, and key-rate durations."""

import math

import numpy as np
from scipy.optimize import least_squares


def nss_zero_rate(
    t: np.ndarray,
    beta0: float,
    beta1: float,
    beta2: float,
    tau1: float,
    beta3: float = 0.0,
    tau2: float = 1.0,
) -> np.ndarray:
    """Evaluate Nelson-Siegel or Nelson-Siegel-Svensson zero rate at tenors t > 0."""
    x1 = t / tau1
    f1 = (1.0 - np.exp(-x1)) / np.maximum(x1, 1e-12)
    f2 = f1 - np.exp(-x1)
    y = beta0 + beta1 * f1 + beta2 * f2
    if beta3 != 0.0:
        x2 = t / tau2
        f3 = (1.0 - np.exp(-x2)) / np.maximum(x2, 1e-12) - np.exp(-x2)
        y = y + beta3 * f3
    return y


def fit_nelson_siegel_svensson(
    maturities: list[float],
    zero_rates: list[float],
    *,
    use_svensson: bool = True,
    eval_tenors: list[float] | None = None,
) -> dict:
    """Calibrate Nelson-Siegel or Svensson yield curve parameters via bounded nonlinear least squares."""
    t = np.asarray(maturities, dtype=float)
    r = np.asarray(zero_rates, dtype=float)
    min_pts = 6 if use_svensson else 4
    if len(t) < min_pts or len(t) != len(r) or np.any(t <= 0):
        raise ValueError(f"At least {min_pts} positive (maturity, zero_rate) points required")

    if use_svensson:
        x0 = np.array([float(r[-1]), float(r[0] - r[-1]), 0.0, 1.5, 0.0, 5.0])
        bounds = ([-0.1, -0.5, -0.5, 0.05, -0.5, 0.05], [0.5, 0.5, 0.5, 30.0, 0.5, 50.0])

        def res_fn(p):
            return nss_zero_rate(t, p[0], p[1], p[2], p[3], p[4], p[5]) - r

        sol = least_squares(res_fn, x0, bounds=bounds, max_nfev=600)
        b0, b1, b2, tau1, b3, tau2 = [float(v) for v in sol.x]
    else:
        x0 = np.array([float(r[-1]), float(r[0] - r[-1]), 0.0, 1.5])
        bounds = ([-0.1, -0.5, -0.5, 0.05], [0.5, 0.5, 0.5, 30.0])

        def res_fn(p):
            return nss_zero_rate(t, p[0], p[1], p[2], p[3]) - r

        sol = least_squares(res_fn, x0, bounds=bounds, max_nfev=600)
        b0, b1, b2, tau1 = [float(v) for v in sol.x]
        b3, tau2 = 0.0, 1.0

    fitted = nss_zero_rate(t, b0, b1, b2, tau1, b3, tau2)
    rmse = float(np.sqrt(np.mean((fitted - r) ** 2)))
    out = {
        "model": "nelson_siegel_svensson" if use_svensson else "nelson_siegel",
        "params": {
            "beta0": b0,
            "beta1": b1,
            "beta2": b2,
            "tau1": tau1,
            "beta3": b3,
            "tau2": tau2,
        },
        "rmse": rmse,
        "fitted_rates": [float(v) for v in fitted],
    }
    if eval_tenors:
        ev_t = np.asarray(eval_tenors, dtype=float)
        if np.any(ev_t <= 0):
            raise ValueError("Evaluation tenors must be positive")
        out["evaluated_rates"] = [float(v) for v in nss_zero_rate(ev_t, b0, b1, b2, tau1, b3, tau2)]
    return out


def bootstrap_zero_curve(instruments: list[dict]) -> list[dict]:
    """Bootstrap continuously compounded zero rates and discount factors from par-coupon instruments."""
    if not instruments:
        raise ValueError("At least one instrument required for bootstrapping")
    ordered = sorted(instruments, key=lambda x: float(x["years"]))
    known_df: list[tuple[float, float]] = [(0.0, 1.0)]

    def interp_df(t: float) -> float:
        for (t0, d0), (t1, d1) in zip(known_df, known_df[1:], strict=False):
            if t0 <= t <= t1:
                w = (t - t0) / (t1 - t0)
                return math.exp(math.log(d0) * (1.0 - w) + math.log(d1) * w)
        return known_df[-1][1]

    out = []
    for inst in ordered:
        maturity = float(inst["years"])
        coupon_rate = float(inst["coupon_rate"])
        freq = int(inst.get("frequency", 2))
        price = float(inst.get("price", 1.0))
        if maturity <= known_df[-1][0] or freq not in {1, 2, 4, 12} or price <= 0:
            raise ValueError(
                "Strictly increasing maturities and valid coupon frequency/price required"
            )
        dt = 1.0 / freq
        coupon = coupon_rate / freq
        # Build payment schedule ending at maturity
        n_periods = round(maturity / dt)
        if abs(n_periods * dt - maturity) > 1e-6 or n_periods < 1:
            raise ValueError("Maturity must be an integer multiple of coupon period")
        pv_prior = sum(coupon * interp_df(i * dt) for i in range(1, n_periods))
        df_m = (price - pv_prior) / (1.0 + coupon)
        if df_m <= 0:
            raise ValueError("Non-positive implied discount factor")
        zero_rate = -math.log(df_m) / maturity
        known_df.append((maturity, df_m))
        out.append({"years": maturity, "discount_factor": df_m, "zero_rate": zero_rate})
    return out


def key_rate_durations(
    cash_flows: list[dict],
    curve: list[dict],
    *,
    bump_bps: float = 1.0,
) -> dict:
    """Compute base dirty price and key-rate duration per curve pillar."""
    if not cash_flows or len(curve) < 2:
        raise ValueError("Cash flows and at least 2 curve pillars required")
    pillars = sorted((float(c["years"]), float(c["zero_rate"])) for c in curve)
    tenors = [t for t, _ in pillars]
    rates = [r for _, r in pillars]

    def price_with(r_vec: list[float]) -> float:
        total = 0.0
        for cf in cash_flows:
            t = float(cf["years"])
            amt = float(cf["amount"])
            if t <= tenors[0]:
                zr = r_vec[0]
            elif t >= tenors[-1]:
                zr = r_vec[-1]
            else:
                zr = float(np.interp(t, tenors, r_vec))
            total += amt * math.exp(-zr * t)
        return total

    base_px = price_with(rates)
    if base_px <= 0:
        raise ValueError("Positive base price required for KRD")
    dr = bump_bps * 1e-4
    krds = {}
    for idx, t in enumerate(tenors):
        up = list(rates)
        dn = list(rates)
        up[idx] += dr
        dn[idx] -= dr
        krd = (price_with(dn) - price_with(up)) / (2.0 * base_px * dr)
        krds[str(t)] = float(krd)
    return {
        "base_price": float(base_px),
        "bump_bps": bump_bps,
        "key_rate_durations": krds,
        "total_krd": float(sum(krds.values())),
    }
