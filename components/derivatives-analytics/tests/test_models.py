"""Tests for GARCH volatility, SVI/SABR calibration, and Heston European option pricing."""

import math

import numpy as np
import pytest

from platform_derivatives.engine import analyze
from platform_derivatives.models import (
    calibrate_sabr_slice,
    calibrate_svi_slice,
    fit_garch_volatility,
    heston_european_price,
    sabr_implied_vol,
    svi_total_variance,
)


def test_garch_svi_sabr_and_heston():
    rng = np.random.default_rng(123)
    returns = rng.normal(0.0, 0.012, 120).tolist()
    garch = analyze({"action": "garch-volatility", "returns": returns, "horizon": 5})
    assert garch["model"] == "GARCH(1,1)"
    assert len(garch["forecast_annualized_vols"]) == 5
    assert all(v > 0 for v in garch["forecast_annualized_vols"])

    # Synthetic noise-free SVI slice recovery
    ks = np.linspace(-0.4, 0.4, 9)
    true_w = svi_total_variance(ks, a=0.02, b=0.15, rho=-0.3, m=0.02, sigma=0.12)
    svi_res = analyze(
        {
            "action": "svi-calibrate",
            "log_moneyness": ks.tolist(),
            "total_variances": true_w.tolist(),
        }
    )
    assert svi_res["rmse"] < 1e-4

    # Synthetic SABR slice recovery
    forward, years = 100.0, 0.5
    strikes = [85.0, 95.0, 100.0, 105.0, 115.0]
    mkt_vols = [
        sabr_implied_vol(forward, k, years, alpha=0.22, beta=0.5, rho=-0.25, nu=0.35)
        for k in strikes
    ]
    sabr_res = analyze(
        {
            "action": "sabr-calibrate",
            "forward": forward,
            "years": years,
            "strikes": strikes,
            "market_vols": mkt_vols,
            "beta": 0.5,
        }
    )
    assert sabr_res["rmse"] < 1e-4

    # Heston call/put parity check
    call = analyze(
        {
            "action": "heston-price",
            "spot": 100.0,
            "strike": 100.0,
            "years": 1.0,
            "rate": 0.03,
            "dividend_yield": 0.01,
            "v0": 0.04,
            "kappa": 2.0,
            "theta": 0.04,
            "sigma": 0.3,
            "rho": -0.5,
            "kind": "call",
        }
    )
    put = heston_european_price(
        100.0,
        100.0,
        1.0,
        0.03,
        0.01,
        v0=0.04,
        kappa=2.0,
        theta=0.04,
        sigma=0.3,
        rho=-0.5,
        kind="put",
    )
    lhs = call["price"] - put["price"]
    rhs = 100.0 * math.exp(-0.01) - 100.0 * math.exp(-0.03)
    assert abs(lhs - rhs) < 1e-4


def test_derivatives_model_validation():
    with pytest.raises(ValueError):
        fit_garch_volatility([0.01] * 10)
    with pytest.raises(ValueError):
        calibrate_svi_slice([0.0, 0.1], [0.02, 0.02])
    with pytest.raises(ValueError):
        calibrate_sabr_slice(100.0, 0.5, [90.0, 100.0], [0.2, 0.2])
    with pytest.raises(ValueError):
        heston_european_price(
            100.0, 100.0, 1.0, 0.02, 0.0, v0=0.04, kappa=1.0, theta=0.04, sigma=0.2, rho=1.2
        )
