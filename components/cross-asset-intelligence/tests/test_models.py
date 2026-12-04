"""Tests for Engle-Granger cointegration, Kalman dynamic hedge ratios, and PCA factors."""

import numpy as np
import pytest

from platform_crossasset.engine import analyze
from platform_crossasset.models import (
    engle_granger_cointegration,
    kalman_dynamic_hedge,
    pca_factor_model,
)


def test_cointegration_kalman_and_pca():
    rng = np.random.default_rng(9)
    x = np.cumsum(rng.normal(0.0, 1.0, 120)) + 50.0
    y = 2.0 + 1.5 * x + rng.normal(0.0, 0.3, 120)

    coint_res = analyze({"mode": "cointegration", "y": y.tolist(), "x": x.tolist()})
    assert coint_res["cointegrated_5pct"] is True
    assert abs(coint_res["beta"] - 1.5) < 0.1

    kalman_res = analyze({"mode": "kalman", "y": y.tolist(), "x": x.tolist(), "delta": 1e-3})
    assert abs(kalman_res["final_beta"] - 1.5) < 0.25
    assert len(kalman_res["betas"]) == 120

    f1 = rng.normal(0.0, 0.02, 60)
    pca_res = analyze(
        {
            "mode": "pca",
            "series": {
                "SPY": (1.0 * f1 + rng.normal(0, 0.002, 60)).tolist(),
                "QQQ": (1.2 * f1 + rng.normal(0, 0.002, 60)).tolist(),
                "IWM": (0.9 * f1 + rng.normal(0, 0.002, 60)).tolist(),
            },
            "n_components": 2,
        }
    )
    assert pca_res["explained_variance_ratio"][0] > 0.90
    assert len(pca_res["factor_scores"]) == 60


def test_crossasset_model_validation():
    with pytest.raises(ValueError):
        engle_granger_cointegration([1.0, 2.0], [1.0, 2.0])
    with pytest.raises(ValueError):
        kalman_dynamic_hedge([1.0, 2.0], [1.0, 2.0], delta=-0.1)
    with pytest.raises(ValueError):
        pca_factor_model({"A": [0.0] * 10, "B": [0.01 * i for i in range(10)]})
