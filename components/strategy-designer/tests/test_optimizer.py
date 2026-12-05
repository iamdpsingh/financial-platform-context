"""Tests for multi-objective constrained strategy parameter optimization."""

import numpy as np
import pytest

from platform_designer.engine import analyze


def test_strategy_parameter_optimization():
    rng = np.random.default_rng(17)
    sig = rng.normal(0.0, 1.0, 80)
    # Causal future return at t+1 positively related to signal at t
    ret = np.concatenate([[0.0], 0.005 * sig[:-1] + rng.normal(0.0, 0.002, 79)])

    res = analyze(
        {
            "mode": "optimize",
            "returns": ret.tolist(),
            "signal": sig.tolist(),
            "cost_bps": 1.0,
            "max_leverage": 1.0,
        }
    )
    assert res["mode"] == "optimize"
    assert res["metrics"]["sharpe"] > 1.0
    assert res["optimal_params"]["scale"] > 0.0

    with pytest.raises(ValueError):
        analyze({"mode": "optimize", "returns": [0.01] * 5, "signal": [0.1] * 5})
