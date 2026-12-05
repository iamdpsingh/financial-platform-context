"""Tests for HistGradientBoosting, RandomForest, Ridge, and PyTorch MLP experiments."""

import numpy as np
import pytest

from platform_lab.engine import analyze


def test_ml_experiments_and_artifact_export():
    rng = np.random.default_rng(7)
    x = rng.normal(0.0, 1.0, (80, 3))
    y = 0.6 * x[:, 0] - 0.3 * x[:, 1] + 0.1 * rng.normal(0.0, 0.2, 80)

    for mtype in ("hist_gbm", "random_forest", "ridge", "pytorch_mlp"):
        res = analyze(
            {
                "action": "ml-experiment",
                "model_type": mtype,
                "feature_names": ["mom", "vol", "carry"],
                "features": x.tolist(),
                "targets": y.tolist(),
                "seed": 42,
            }
        )
        assert res["model_type"] == mtype
        assert res["test_metrics"]["spearman_ic"] > 0.5
        assert res["test_metrics"]["directional_accuracy"] > 0.7
        if mtype == "pytorch_mlp":
            assert res["exported_artifact"]["framework"] == "pytorch_mlp"
            assert len(res["exported_artifact"]["weights_payload"]["layers"]) == 2
        if mtype == "ridge":
            assert res["exported_artifact"]["framework"] == "linear_v1"


def test_ml_experiment_validation():
    with pytest.raises(ValueError):
        analyze(
            {
                "action": "ml-experiment",
                "feature_names": ["a"],
                "features": [[1.0]] * 10,
                "targets": [0.1] * 10,
            }
        )
    with pytest.raises(ValueError):
        analyze(
            {
                "action": "ml-experiment",
                "model_type": "unknown",
                "feature_names": ["a", "b"],
                "features": [[1.0, 2.0]] * 40,
                "targets": [0.1] * 40,
            }
        )
