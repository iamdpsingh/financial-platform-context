"""Tests for EVT GPD Peaks-Over-Threshold, Cornish-Fisher VaR, and Liquidity-Adjusted VaR."""

import numpy as np
import pytest

from platform_riskmetrics.engine import analyze


def test_evt_cornish_fisher_and_lvar():
    rng = np.random.default_rng(33)
    # Heavy-tailed Student-t losses
    losses = (rng.standard_t(4, size=300) * 1000.0).tolist()
    evt = analyze({"mode": "evt", "losses": losses, "threshold_quantile": 0.85, "confidence": 0.99})
    assert evt["evt_es"] >= evt["evt_var"] > evt["threshold_u"]

    # Strongly negatively skewed & fat-tailed returns -> Cornish-Fisher VaR exceeds Gaussian VaR
    rets = (rng.normal(0.0, 0.008, 250) - rng.exponential(0.015, 250)).tolist()
    rets[0] = -0.12
    rets[1] = -0.10
    cf = analyze({"mode": "cornish_fisher", "returns": rets, "confidence": 0.99, "nav": 100_000.0})
    assert cf["skewness"] < -0.5
    assert cf["cornish_fisher_var"] > cf["gaussian_var"]

    lvar = analyze(
        {
            "mode": "lvar",
            "base_var": 5000.0,
            "holding_days": 2.0,
            "positions": [{"notional": 100_000.0, "spread_bps": 10.0, "spread_std_bps": 2.0}],
        }
    )
    assert lvar["lvar"] > lvar["scaled_market_var"]


def test_tail_risk_validation():
    with pytest.raises(ValueError):
        analyze({"mode": "evt", "losses": [1.0] * 10})
    with pytest.raises(ValueError):
        analyze({"mode": "cornish_fisher", "returns": [0.01] * 5})
    with pytest.raises(ValueError):
        analyze({"mode": "lvar", "base_var": -1.0, "positions": []})
