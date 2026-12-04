"""Tests for SARIMAX, ExponentialSmoothing, Ridge lag, and VAR econometric forecasting."""

import math

import pytest

from platform_forecasting.engine import analyze
from platform_forecasting.models import forecast_series, forecast_var


def _monthly_observations(n=24):
    obs = []
    for i in range(n):
        y = 2024 + i // 12
        m = (i % 12) + 1
        period = f"{y:04d}-{m:02d}-01"
        val = 100.0 + 1.5 * i + 2.0 * math.sin(i)
        obs.append(
            {
                "period": period,
                "available_at": f"{y:04d}-{m:02d}-28T12:00:00Z",
                "captured_at": f"{y:04d}-{m:02d}-28T12:05:00Z",
                "value": f"{val:.4f}",
                "revision": "1",
                "citation": f"obs:{i}",
            }
        )
    return obs


def test_sarimax_ets_ridge_and_var():
    obs = _monthly_observations(30)
    for model in ("sarimax", "ets", "ridge_lags"):
        out = analyze(
            {
                "model": model,
                "observations": obs,
                "horizon": 3,
                "season_length": 12,
                "known_at": "2026-12-31T00:00:00Z",
            }
        )
        assert out["model"] == model
        assert len(out["point_forecasts"]) == 3
        assert len(out["intervals_95"]) == 3
        for pt, (lo, hi) in zip(out["point_forecasts"], out["intervals_95"], strict=True):
            assert lo <= pt <= hi

    var_out = analyze(
        {
            "model": "var",
            "horizon": 2,
            "series": {
                "gdp": [1.0 + 0.2 * i + 0.05 * math.sin(i) for i in range(25)],
                "cpi": [2.0 + 0.1 * i + 0.04 * math.cos(i) for i in range(25)],
            },
        }
    )
    assert var_out["model"] == "var"
    assert len(var_out["forecasts"]["gdp"]) == 2
    assert len(var_out["forecasts"]["cpi"]) == 2


def test_forecast_validation_guards():
    with pytest.raises(ValueError):
        forecast_series([1.0, 2.0, 3.0], horizon=1, model="sarimax")
    with pytest.raises(ValueError):
        forecast_series([float(i) for i in range(15)], horizon=1, model="unknown")
    with pytest.raises(ValueError):
        forecast_var({"only_one": [1.0] * 15}, horizon=1)
    with pytest.raises(ValueError):
        forecast_var({"a": [1.0, 2.0], "b": [1.0, 2.0]}, horizon=1, maxlags=2)
