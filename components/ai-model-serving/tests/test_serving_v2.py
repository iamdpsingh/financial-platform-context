"""Tests for finplatform-model-v2 PyTorch MLP / tree ensemble serving, PSI drift, and shadow routing."""

import pytest
from fastapi.testclient import TestClient

from platform_models.api import create_app
from platform_models.common import sha
from platform_models.service import Conflict, InputError, Registry, initialize_token, read_token
from platform_models.serving_v2 import RegistryV2, compute_psi


def _pytorch_artifact(version="v2.0"):
    return {
        "format": "finplatform-model-v2",
        "name": "alpha_mlp",
        "version": version,
        "framework": "pytorch_mlp",
        "task": "binary_classification",
        "features": [
            {
                "name": "mom",
                "minimum": -5.0,
                "maximum": 5.0,
                "mean": 0.0,
                "scale": 1.0,
                "baseline_edges": [-2.0, -0.5, 0.5, 2.0],
                "baseline_probs": [0.25, 0.50, 0.25],
            },
            {"name": "vol", "minimum": 0.0, "maximum": 5.0, "mean": 0.0, "scale": 1.0},
        ],
        "weights_payload": {
            "activation": "tanh",
            "layers": [
                {"weight": [[1.0, -0.5], [0.5, 0.5]], "bias": [0.0, 0.0]},
                {"weight": [[1.2, 0.4]], "bias": [0.1]},
            ],
        },
        "training_digest": sha(b"train-split"),
        "calibration_metrics": {"auc": 0.72},
    }


def _tree_artifact(version="v2.1"):
    return {
        "format": "finplatform-model-v2",
        "name": "alpha_mlp",
        "version": version,
        "framework": "tree_ensemble",
        "task": "binary_classification",
        "features": [
            {"name": "mom", "minimum": -5.0, "maximum": 5.0, "mean": 0.0, "scale": 1.0},
            {"name": "vol", "minimum": 0.0, "maximum": 5.0, "mean": 0.0, "scale": 1.0},
        ],
        "weights_payload": {
            "base_score": 0.0,
            "learning_rate": 1.0,
            "trees": [
                {
                    "feature": [0, -1, -1],
                    "threshold": [0.0, -2.0, -2.0],
                    "children_left": [1, -1, -1],
                    "children_right": [2, -1, -1],
                    "value": [0.0, -1.0, 1.5],
                }
            ],
        },
        "training_digest": sha(b"tree-split"),
    }


def test_pytorch_tree_shadow_and_psi_drift_and_http(tmp_path):
    root = tmp_path / "models"
    key_path = initialize_token(root)
    token = read_token(key_path)
    reg = Registry(root)
    v2 = RegistryV2(reg)

    r1 = v2.register_v2(_pytorch_artifact("v2.0"))
    r2 = v2.register_v2(_tree_artifact("v2.1"))
    assert r1["framework"] == "pytorch_mlp"
    assert r2["framework"] == "tree_ensemble"

    v2.deploy_v2("alpha_mlp", stable="v2.0", shadow="v2.1")
    desc = v2.describe_v2("alpha_mlp")
    assert desc["route"]["shadow"] == "v2.1"

    # Prediction with strong positive shift triggers PSI drift warning/alert
    res = v2.predict_v2(
        "alpha_mlp",
        {
            "request_id": "req-1",
            "rows": [
                {"mom": 1.8, "vol": 0.2},
                {"mom": 1.9, "vol": 0.3},
                {"mom": 1.7, "vol": 0.1},
                {"mom": 1.6, "vol": 0.2},
            ],
        },
    )
    assert len(res["outputs"]) == 4
    assert res["outputs"][0]["label"] == "positive"
    assert res["shadow"]["version"] == "v2.1"
    assert res["drift"]["mom"]["psi"] > 0.25
    assert res["drift"]["mom"]["status"] == "alert"

    # HTTP /v2 endpoints via FastAPI TestClient
    app = create_app(root, key_path)
    client = TestClient(app)
    hdrs = {"Authorization": f"Bearer {token}"}
    assert client.get("/v2/models/alpha_mlp", headers=hdrs).status_code == 200
    http_pred = client.post(
        "/v2/predict/alpha_mlp",
        headers=hdrs,
        json={"request_id": "http-1", "rows": [{"mom": -1.5, "vol": 0.8}]},
    )
    assert http_pred.status_code == 200
    assert http_pred.json()["shadow"]["version"] == "v2.1"


def test_v2_validation_and_psi_edges(tmp_path):
    assert compute_psi([0.0, 1.0, 2.0], [0.5, 0.5], []) == 0.0
    reg = Registry(tmp_path / "m")
    v2 = RegistryV2(reg)
    v2.register_v2(_pytorch_artifact("v1"))
    with pytest.raises(Conflict):
        bad = _pytorch_artifact("v1")
        bad["calibration_metrics"] = {"auc": 0.99}
        v2.register_v2(bad)
    with pytest.raises(InputError):
        v2.deploy_v2("alpha_mlp", stable="v1", shadow="v1")
    with pytest.raises(InputError):
        v2.predict_v2("alpha_mlp", {"rows": [{"mom": 100.0, "vol": 0.1}], "version": "v1"})
    with pytest.raises(ValueError):
        bad_feat = _pytorch_artifact("v2")
        bad_feat["features"][0]["baseline_probs"] = [0.2, 0.2, 0.2]
        v2.register_v2(bad_feat)
