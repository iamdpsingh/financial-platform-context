"""Tests for vectorized Polars/NumPy multi-asset causal backtester."""

import pytest

from platform_backtest.engine import analyze


def test_vectorized_backtest_causal_lag_and_metrics():
    prices = {
        "AAPL": [100.0, 102.0, 105.0, 104.0, 108.0, 110.0],
        "MSFT": [200.0, 200.0, 204.0, 202.0, 206.0, 210.0],
    }
    weights = {
        "AAPL": [0.5, 0.6, 0.7, 0.7, 0.8, 0.8],
        "MSFT": [0.5, 0.4, 0.3, 0.3, 0.2, 0.2],
    }
    res = analyze(
        {
            "mode": "vectorized",
            "prices": prices,
            "target_weights": weights,
            "cost_bps": 2.0,
            "initial_nav": 100_000.0,
        }
    )
    assert res["mode"] == "vectorized"
    assert res["final_nav"] > 100_000.0
    assert res["sharpe"] > 0.0
    assert len(res["equity_curve"]) == 6
    # First bar uses w_exec=0 so equity_curve[0] == initial_nav
    assert res["equity_curve"][0] == 100_000.0


def test_vectorized_backtest_validation():
    with pytest.raises(ValueError):
        analyze(
            {
                "mode": "vectorized",
                "prices": {"A": [100.0, 101.0]},
                "target_weights": {"A": [1.0, 1.0]},
            }
        )
    with pytest.raises(ValueError):
        analyze(
            {
                "mode": "vectorized",
                "prices": {"A": [100.0, -5.0, 102.0, 103.0, 104.0]},
                "target_weights": {"A": [0.5] * 5},
            }
        )
