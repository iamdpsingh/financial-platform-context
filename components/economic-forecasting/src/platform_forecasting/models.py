"""Econometric (SARIMAX, ExponentialSmoothing, VAR) and Ridge lag forecasting with intervals."""

import math
import statistics

import numpy as np
from sklearn.linear_model import Ridge
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.vector_ar.var_model import VAR


def forecast_series(
    values: list[float],
    *,
    horizon: int,
    model: str,
    season_length: int = 12,
    order: tuple[int, int, int] = (1, 1, 0),
) -> dict:
    """Fit a univariate econometric or ML lag model on a causal history and return h-step intervals."""
    y = np.asarray(values, dtype=float)
    if len(y) < 8:
        raise ValueError("At least 8 observations required for econometric forecasting")
    if horizon < 1 or horizon > 24:
        raise ValueError("Horizon must be in [1, 24]")

    if model == "sarimax":
        fitted = SARIMAX(
            y,
            order=order,
            enforce_stationarity=False,
            enforce_invertibility=False,
        ).fit(disp=False)
        pred = fitted.get_forecast(steps=horizon)
        mean = pred.predicted_mean.tolist()
        ci = pred.conf_int(alpha=0.05)
        intervals = [[float(row[0]), float(row[1])] for row in np.asarray(ci)]
        return {
            "model": "sarimax",
            "point_forecasts": [float(x) for x in mean],
            "intervals_95": intervals,
            "aic": float(fitted.aic),
            "bic": float(fitted.bic),
        }

    if model == "ets":
        use_season = "add" if len(y) >= 2 * season_length and season_length >= 2 else None
        fitted = ExponentialSmoothing(
            y,
            trend="add",
            seasonal=use_season,
            seasonal_periods=season_length if use_season else None,
        ).fit(optimized=True)
        fc = fitted.forecast(steps=horizon).tolist()
        resid = np.asarray(fitted.resid, dtype=float)
        sigma = float(np.std(resid, ddof=1)) if len(resid) > 2 else 0.0
        intervals = [
            [float(val - 1.96 * sigma * math.sqrt(h)), float(val + 1.96 * sigma * math.sqrt(h))]
            for h, val in enumerate(fc, start=1)
        ]
        return {
            "model": "ets",
            "point_forecasts": [float(x) for x in fc],
            "intervals_95": intervals,
            "aic": float(fitted.aic),
            "bic": float(fitted.bic),
        }

    if model == "ridge_lags":
        lags = min(4, max(2, len(y) // 4))
        x_mat = np.array([y[i - lags : i] for i in range(lags, len(y))], dtype=float)
        y_vec = y[lags:]
        reg = Ridge(alpha=1.0).fit(x_mat, y_vec)
        resid = y_vec - reg.predict(x_mat)
        sigma = float(np.std(resid, ddof=1)) if len(resid) > 2 else float(statistics.stdev(y))
        buf = list(y[-lags:])
        fc = []
        intervals = []
        for h in range(1, horizon + 1):
            nxt = float(reg.predict(np.array([buf[-lags:]], dtype=float))[0])
            fc.append(nxt)
            buf.append(nxt)
            w = 1.96 * sigma * math.sqrt(h)
            intervals.append([nxt - w, nxt + w])
        return {
            "model": "ridge_lags",
            "point_forecasts": fc,
            "intervals_95": intervals,
            "aic": None,
            "bic": None,
        }

    raise ValueError(f"Unsupported econometric model '{model}'")


def forecast_var(
    series_dict: dict[str, list[float]], *, horizon: int = 3, maxlags: int = 2
) -> dict:
    """Fit a multivariate VAR(p) model across aligned macro/economic series."""
    names = sorted(series_dict)
    if len(names) < 2:
        raise ValueError("VAR requires at least 2 series")
    mat = np.column_stack([np.asarray(series_dict[n], dtype=float) for n in names])
    if len(mat) < maxlags + 6:
        raise ValueError("Insufficient observations for VAR")
    fitted = VAR(mat).fit(maxlags=maxlags)
    fc = fitted.forecast(mat[-fitted.k_ar :], steps=horizon)
    return {
        "model": "var",
        "series": names,
        "k_ar": int(fitted.k_ar),
        "aic": float(fitted.aic),
        "forecasts": {
            name: [float(fc[h, i]) for h in range(horizon)] for i, name in enumerate(names)
        },
    }
