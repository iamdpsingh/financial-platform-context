"""GARCH/EGARCH volatility, SVI/SABR smile calibration, and Heston Fourier option pricing."""

import math

import numpy as np
from arch import arch_model
from scipy.integrate import quad
from scipy.optimize import least_squares


def fit_garch_volatility(
    returns: list[float],
    *,
    vol: str = "GARCH",
    p: int = 1,
    q: int = 1,
    horizon: int = 5,
    annualization: int = 252,
) -> dict:
    """Fit GARCH(p,q) or EGARCH(p,q) on decimal return series and forecast conditional volatility."""
    r = np.asarray(returns, dtype=float)
    if len(r) < 30:
        raise ValueError("At least 30 return observations required for GARCH estimation")
    if vol not in {"GARCH", "EGARCH"} or horizon < 1 or horizon > 60:
        raise ValueError("Unsupported GARCH specification or horizon")
    scale = 100.0
    am = arch_model(r * scale, mean="Zero", vol=vol, p=p, q=q, dist="normal", rescale=False)
    res = am.fit(disp="off")
    fc = res.forecast(horizon=horizon, reindex=False)
    var_fc = np.asarray(fc.variance.iloc[-1], dtype=float) / (scale**2)
    ann_vol_fc = np.sqrt(np.maximum(var_fc, 0.0) * annualization).tolist()
    cond_vol = (np.asarray(res.conditional_volatility, dtype=float) / scale).tolist()
    return {
        "model": f"{vol}({p},{q})",
        "params": {str(k): float(v) for k, v in res.params.items()},
        "loglikelihood": float(res.loglikelihood),
        "aic": float(res.aic),
        "bic": float(res.bic),
        "last_conditional_daily_vol": float(cond_vol[-1]),
        "forecast_annualized_vols": [float(v) for v in ann_vol_fc],
    }


def svi_total_variance(
    k: np.ndarray, a: float, b: float, rho: float, m: float, sigma: float
) -> np.ndarray:
    diff = k - m
    return a + b * (rho * diff + np.sqrt(diff * diff + sigma * sigma))


def calibrate_svi_slice(log_moneyness: list[float], total_variances: list[float]) -> dict:
    """Calibrate Gatheral raw SVI parameters to an option slice's total implied variances."""
    k = np.asarray(log_moneyness, dtype=float)
    w = np.asarray(total_variances, dtype=float)
    if len(k) < 5 or len(k) != len(w) or np.any(w <= 0):
        raise ValueError("At least 5 positive total-variance observations required for SVI")

    x0 = np.array([float(np.min(w) * 0.5), 0.1, -0.2, 0.0, 0.1])
    lower = np.array([-1.0, 1e-6, -0.999, -2.0, 1e-4])
    upper = np.array([5.0, 5.0, 0.999, 2.0, 5.0])

    def residuals(params):
        a, b, rho, m, sigma = params
        pred = svi_total_variance(k, a, b, rho, m, sigma)
        min_var_pen = max(0.0, -(a + b * sigma * math.sqrt(max(1e-8, 1.0 - rho * rho)))) * 100.0
        return np.append(pred - w, min_var_pen)

    sol = least_squares(residuals, x0, bounds=(lower, upper), max_nfev=500)
    a, b, rho, m, sigma = [float(v) for v in sol.x]
    fitted = svi_total_variance(k, a, b, rho, m, sigma)
    rmse = float(np.sqrt(np.mean((fitted - w) ** 2)))
    return {
        "a": a,
        "b": b,
        "rho": rho,
        "m": m,
        "sigma": sigma,
        "rmse": rmse,
        "fitted_total_variances": [float(v) for v in fitted],
    }


def sabr_implied_vol(
    forward: float, strike: float, years: float, *, alpha: float, beta: float, rho: float, nu: float
) -> float:
    """Hagan et al. (2002) lognormal SABR implied volatility approximation."""
    if forward <= 0 or strike <= 0 or years <= 0 or alpha <= 0 or nu < 0 or abs(rho) >= 1:
        raise ValueError("Invalid SABR parameters")
    if abs(forward - strike) <= 1e-10 * forward:
        f_pow = forward ** (1.0 - beta)
        term = (
            ((1.0 - beta) ** 2 / 24.0) * (alpha**2) / (f_pow**2)
            + 0.25 * rho * beta * nu * alpha / f_pow
            + ((2.0 - 3.0 * rho * rho) / 24.0) * (nu**2)
        )
        return float((alpha / f_pow) * (1.0 + term * years))

    fk = forward * strike
    fk_pow = fk ** ((1.0 - beta) / 2.0)
    log_fk = math.log(forward / strike)
    z = (nu / alpha) * fk_pow * log_fk
    root = math.sqrt(max(1e-14, 1.0 - 2.0 * rho * z + z * z))
    x_z = math.log((root + z - rho) / (1.0 - rho))
    z_over_x = z / x_z if abs(x_z) > 1e-12 else 1.0
    denom = fk_pow * (
        1.0 + ((1.0 - beta) ** 2 / 24.0) * (log_fk**2) + ((1.0 - beta) ** 4 / 1920.0) * (log_fk**4)
    )
    corr = (
        ((1.0 - beta) ** 2 / 24.0) * (alpha**2) / (fk ** (1.0 - beta))
        + 0.25 * rho * beta * nu * alpha / fk_pow
        + ((2.0 - 3.0 * rho * rho) / 24.0) * (nu**2)
    )
    return float((alpha / denom) * z_over_x * (1.0 + corr * years))


def calibrate_sabr_slice(
    forward: float,
    years: float,
    strikes: list[float],
    market_vols: list[float],
    *,
    beta: float = 0.5,
) -> dict:
    """Calibrate SABR (alpha, rho, nu) for fixed beta to market implied volatilities."""
    if len(strikes) < 4 or len(strikes) != len(market_vols):
        raise ValueError("At least 4 strike/volatility pairs required for SABR calibration")
    k_arr = [float(s) for s in strikes]
    v_arr = np.asarray(market_vols, dtype=float)
    x0 = np.array([float(np.mean(v_arr)) * (forward ** (1.0 - beta)), -0.2, 0.3])
    bounds = ([1e-5, -0.999, 1e-5], [5.0, 0.999, 5.0])

    def res_fn(params):
        alpha, rho, nu = params
        pred = np.array(
            [
                sabr_implied_vol(
                    forward, k, years, alpha=float(alpha), beta=beta, rho=float(rho), nu=float(nu)
                )
                for k in k_arr
            ]
        )
        return pred - v_arr

    sol = least_squares(res_fn, x0, bounds=bounds, max_nfev=400)
    alpha, rho, nu = [float(x) for x in sol.x]
    fitted = [
        sabr_implied_vol(forward, k, years, alpha=alpha, beta=beta, rho=rho, nu=nu) for k in k_arr
    ]
    rmse = float(np.sqrt(np.mean((np.asarray(fitted) - v_arr) ** 2)))
    return {
        "alpha": alpha,
        "beta": beta,
        "rho": rho,
        "nu": nu,
        "rmse": rmse,
        "fitted_vols": fitted,
    }


def heston_european_price(
    spot: float,
    strike: float,
    years: float,
    rate: float,
    dividend_yield: float,
    *,
    v0: float,
    kappa: float,
    theta: float,
    sigma: float,
    rho: float,
    kind: str = "call",
) -> dict:
    """Semi-analytical Heston (1993) / Albrecher et al. European call/put option pricer."""
    if spot <= 0 or strike <= 0 or years <= 0 or v0 <= 0 or kappa <= 0 or theta <= 0 or sigma <= 0:
        raise ValueError("Positive Heston parameters required")
    if abs(rho) >= 1.0 or kind not in {"call", "put"}:
        raise ValueError("Invalid Heston correlation or option kind")

    log_f = math.log(spot) + (rate - dividend_yield) * years
    log_k = math.log(strike)

    def char_func(u: complex, j: int) -> complex:
        b_j = kappa - rho * sigma if j == 1 else kappa
        u_shift = u - 1j if j == 1 else u
        d = np.sqrt(
            (rho * sigma * 1j * u_shift - b_j) ** 2
            + sigma * sigma * (1j * u_shift + u_shift * u_shift)
        )
        # Albrecher et al. (2007) Little Heston Trap formulation (numerically stable)
        g = (b_j - rho * sigma * 1j * u_shift - d) / (b_j - rho * sigma * 1j * u_shift + d)
        exp_dt = np.exp(-d * years)
        c_term = (kappa * theta / (sigma * sigma)) * (
            (b_j - rho * sigma * 1j * u_shift - d) * years
            - 2.0 * np.log((1.0 - g * exp_dt) / (1.0 - g))
        )
        d_term = ((b_j - rho * sigma * 1j * u_shift - d) / (sigma * sigma)) * (
            (1.0 - exp_dt) / (1.0 - g * exp_dt)
        )
        return np.exp(c_term + d_term * v0 + 1j * u * log_f)

    def prob(j: int) -> float:
        def integrand(u: float) -> float:
            cf = char_func(complex(u, 0.0), j)
            val = (np.exp(-1j * u * log_k) * cf / (1j * u)).real
            return float(val)

        integral, _ = quad(integrand, 1e-6, 120.0, limit=150)
        return 0.5 + integral / math.pi

    p1 = prob(1)
    p2 = prob(2)
    call_px = max(
        0.0, spot * math.exp(-dividend_yield * years) * p1 - strike * math.exp(-rate * years) * p2
    )
    if kind == "call":
        px = call_px
    else:
        px = max(
            0.0,
            call_px - spot * math.exp(-dividend_yield * years) + strike * math.exp(-rate * years),
        )
    return {"price": float(px), "p1": float(p1), "p2": float(p2), "kind": kind}
