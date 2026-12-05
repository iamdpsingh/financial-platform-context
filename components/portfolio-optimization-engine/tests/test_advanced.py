"""Tests for Black-Litterman, HRP, convex CVaR optimization, and Ledoit-Wolf shrinkage."""

import numpy as np
import pytest

from platform_optimization.engine import analyze


def test_black_litterman_hrp_cvar_and_ledoit_wolf():
    rng = np.random.default_rng(21)
    assets = ["EQ", "BOND", "GOLD"]
    rets = rng.normal([0.0005, 0.0002, 0.0003], [0.015, 0.005, 0.010], (100, 3))

    lw = analyze({"mode": "ledoit_wolf", "assets": assets, "returns": rets.tolist()})
    assert 0.0 <= lw["shrinkage"] <= 1.0
    cov = lw["covariance"]

    hrp = analyze({"mode": "hrp", "assets": assets, "covariance": cov})
    assert abs(sum(hrp["weights"].values()) - 1.0) < 1e-6
    assert hrp["weights"]["BOND"] > hrp["weights"]["EQ"]  # lower vol gets larger HRP allocation

    bl = analyze(
        {
            "mode": "black_litterman",
            "assets": assets,
            "covariance": cov,
            "market_weights": [0.5, 0.3, 0.2],
            "pick_matrix": [[1.0, -1.0, 0.0]],
            "view_returns": [0.001],
            "view_confidences": [0.8],
        }
    )
    assert abs(sum(bl["weights"].values()) - 1.0) < 1e-5
    assert bl["posterior_returns"][0] > bl["implied_prior_returns"][0]

    cvar = analyze(
        {
            "mode": "cvar",
            "assets": assets,
            "scenarios": rets.tolist(),
            "confidence": 0.95,
            "min_weight": 0.05,
            "max_weight": 0.80,
        }
    )
    assert abs(sum(cvar["weights"].values()) - 1.0) < 1e-5
    assert cvar["cvar"] >= cvar["var"] - 1e-6


def test_advanced_optimization_validation():
    with pytest.raises(ValueError):
        analyze({"mode": "ledoit_wolf", "assets": ["A", "B"], "returns": [[0.1, 0.2]]})
    with pytest.raises(ValueError):
        analyze({"mode": "hrp", "assets": ["A"], "covariance": [[1.0]]})
    with pytest.raises(ValueError):
        analyze({"mode": "cvar", "assets": ["A", "B"], "scenarios": [[0.01, 0.02]] * 5})
