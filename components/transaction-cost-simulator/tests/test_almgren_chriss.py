"""Tests for Almgren-Chriss optimal execution trajectory."""

import pytest

from platform_costs.engine import analyze


def test_almgren_chriss_front_loaded_vs_twap():
    res = analyze(
        {
            "mode": "almgren_chriss",
            "total_shares": 10_000.0,
            "horizon_steps": 10,
            "volatility": 0.02,
            "eta_temp": 0.001,
            "gamma_perm": 0.0001,
            "risk_aversion": 0.5,
            "tau": 1.0,
        }
    )
    assert res["mode"] == "almgren_chriss"
    assert abs(sum(res["trade_schedule"]) - 10_000.0) < 1e-6
    # Risk-averse optimal schedule front-loads execution (first trade > last trade)
    assert res["trade_schedule"][0] > res["trade_schedule"][-1]
    # Lower shortfall variance than TWAP
    assert res["shortfall_variance"] < res["twap_shortfall_variance"]

    # Risk-neutral reduces to TWAP
    twap = analyze(
        {
            "mode": "almgren_chriss",
            "total_shares": 1000.0,
            "horizon_steps": 5,
            "volatility": 0.02,
            "eta_temp": 0.001,
            "gamma_perm": 0.0,
            "risk_aversion": 0.0,
        }
    )
    assert all(abs(t - 200.0) < 1e-6 for t in twap["trade_schedule"])


def test_almgren_chriss_validation():
    with pytest.raises(ValueError):
        analyze(
            {
                "mode": "almgren_chriss",
                "total_shares": -100.0,
                "horizon_steps": 5,
                "volatility": 0.02,
                "eta_temp": 0.001,
                "risk_aversion": 0.1,
            }
        )
