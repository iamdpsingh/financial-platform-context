"""Tests for evolutionary symbolic alpha discovery and Bayesian GP hyperparameter search."""

import numpy as np
import pytest

from platform_scout.engine import analyze


def test_symbolic_discovery_and_bayesian_search():
    rng = np.random.default_rng(19)
    f1 = rng.normal(0.0, 1.0, 60)
    f2 = rng.normal(0.0, 1.0, 60)
    fwd = 0.02 * (f1 - f2) + rng.normal(0.0, 0.002, 60)

    sym = analyze(
        {
            "mode": "symbolic_discovery",
            "features": {"mom": f1.tolist(), "rev": f2.tolist()},
            "forward_returns": fwd.tolist(),
            "population_size": 12,
            "generations": 3,
            "seed": 5,
        }
    )
    assert sym["mode"] == "symbolic_discovery"
    assert len(sym["candidates"]) >= 1
    assert sym["candidates"][0]["validation_abs_ic"] > 0.3

    gp = analyze(
        {
            "mode": "bayesian_search",
            "bounds": {"window": [5.0, 60.0], "threshold": [0.0, 0.5]},
            "observations": [
                {"params": {"window": 10.0, "threshold": 0.1}, "score": 0.8},
                {"params": {"window": 20.0, "threshold": 0.2}, "score": 1.4},
                {"params": {"window": 40.0, "threshold": 0.4}, "score": 0.6},
            ],
            "n_candidates": 2,
            "seed": 42,
        }
    )
    assert len(gp["proposals"]) == 2
    assert 5.0 <= gp["proposals"][0]["params"]["window"] <= 60.0


def test_discovery_validation():
    with pytest.raises(ValueError):
        analyze(
            {
                "mode": "symbolic_discovery",
                "features": {"only": [1.0] * 30},
                "forward_returns": [0.1] * 30,
            }
        )
    with pytest.raises(ValueError):
        analyze({"mode": "bayesian_search", "bounds": {"w": [1, 2]}, "observations": []})
