import json
import math
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from platform_models.api import create_app
from platform_models.cli import main
from platform_models.common import ComponentError, sha
from platform_models.service import (
    Conflict,
    Deadline,
    InputError,
    Integrity,
    Missing,
    Model,
    Registry,
    initialize_token,
    read_token,
)


def artifact(version="v1", *, task="linear_regression", weight=2.0, bias=1.0):
    return {
        "name": "signal",
        "version": version,
        "task": task,
        "features": [{"name": "x", "minimum": -10.0, "maximum": 10.0}],
        "weights": [weight],
        "bias": bias,
        "training_source": "synthetic-hand-checked-fixture",
        "training_digest": sha({"fixture": "not-a-financial-model"}),
    }


@pytest.fixture
def registry(tmp_path):
    registry = Registry(tmp_path / "models")
    registry.register(artifact())
    registry.deploy("signal", "v1")
    return registry


def test_known_linear_outputs_preprocessing_idempotency_and_restart(registry):
    response = registry.predict("signal", {"request_id": "first", "rows": [{"x": 3}, {"x": -2}]})
    assert [row["value"] for row in response["outputs"]] == [7, -3]
    assert (
        registry.predict("signal", {"request_id": "first", "rows": [{"x": 3}, {"x": -2}]})
        == response
    )
    assert (
        Registry(registry.root).predict(
            "signal", {"request_id": "first", "rows": [{"x": 3}, {"x": -2}]}
        )
        == response
    )
    assert registry.metrics()["requests"][0]["count"] == 1
    with pytest.raises(Conflict):
        registry.predict("signal", {"request_id": "first", "rows": [{"x": 4}]})
    value = artifact("scaled")
    value["features"][0].update(mean=1.0, scale=2.0)
    registry.register(value)
    assert (
        registry.predict(
            "signal", {"request_id": "scaled", "version": "scaled", "rows": [{"x": 5}]}
        )["outputs"][0]["value"]
        == 5
    )
    with registry.db.transaction() as db:
        assert '"rows"' not in db.execute("SELECT response FROM receipts LIMIT 1").fetchone()[0]


def test_logistic_outputs_and_numerical_stability(tmp_path):
    r = Registry(tmp_path / "logistic")
    model = artifact(task="binary_logistic", weight=1.0, bias=0.0)
    model["features"][0].update(minimum=-1e12, maximum=1e12)
    r.register(model)
    r.deploy("signal", "v1")
    out = r.predict(
        "signal",
        {
            "request_id": "logistic",
            "rows": [{"x": 0}, {"x": math.log(3)}, {"x": 1e12}, {"x": -1e12}],
        },
    )["outputs"]
    assert out[0] == {"probability": 0.5, "label": "positive"}
    assert out[1]["probability"] == pytest.approx(0.75)
    assert [row["probability"] for row in out[2:]] == [1, 0]


def test_canary_consistency_rollout_rollback_and_receipt_pinning(registry):
    registry.register(artifact("v2", weight=3.0))
    registry.deploy("signal", "v1", canary="v2", percent=50, expected_revision=1)
    versions = set()
    for i in range(20):
        response = registry.predict("signal", {"request_id": f"canary-{i}", "rows": [{"x": 1}]})
        expected = "v2" if int(sha(f"canary-{i}".encode()), 16) % 100 < 50 else "v1"
        assert response["version"] == expected
        versions.add(expected)
    assert versions == {"v1", "v2"}
    pinned = registry.predict("signal", {"request_id": "pinned", "rows": [{"x": 1}]})
    assert registry.rollback("signal", 2)["stable"] == "v1"
    registry.deploy("signal", "v2", expected_revision=3)
    assert registry.predict("signal", {"request_id": "pinned", "rows": [{"x": 1}]}) == pinned
    assert (
        registry.predict("signal", {"request_id": "latest", "rows": [{"x": 1}]})["version"] == "v2"
    )
    with pytest.raises(Conflict):
        registry.deploy("signal", "v1", expected_revision=1)


def test_competing_deployments_cas_and_incompatible_canary(registry):
    registry.register(artifact("v2"))

    def deploy(_):
        try:
            registry.deploy("signal", "v2", expected_revision=1)
            return True
        except Conflict:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(pool.map(deploy, range(2))) == 1
    wrong = artifact("wrong")
    wrong["features"][0]["name"] = "different"
    registry.register(wrong)
    with pytest.raises(Conflict):
        registry.deploy("signal", "v2", canary="wrong", percent=10, expected_revision=2)
    with pytest.raises(InputError):
        registry.deploy("signal", "v2", canary="v2", percent=10, expected_revision=2)
    with pytest.raises(InputError):
        registry.deploy("signal", "v2", percent=1, expected_revision=2)


def test_immutable_artifact_integrity_and_missing_model(registry):
    assert registry.register(artifact())["version"] == "v1"
    with pytest.raises(Conflict):
        registry.register(artifact(weight=9.0))
    with pytest.raises(Missing):
        registry.describe("missing")
    with pytest.raises(Conflict):
        registry.rollback("signal", 1)
    path = next((registry.root / "artifacts").glob("*.json"))
    path.write_bytes(b"corrupt")
    with pytest.raises(Integrity):
        registry.predict("signal", {"request_id": "corrupt", "rows": [{"x": 1}]})
    with pytest.raises(Integrity):
        registry.register(artifact())


@pytest.mark.parametrize(
    "rows",
    [
        [{"wrong": 1}],
        [{"x": 11}],
        [{"x": True}],
        [{"x": float("nan")}],
        [{"x": float("inf")}],
        [{"x": 10**400}],
        [],
    ],
)
def test_bad_features_never_publish_a_receipt(registry, rows):
    with pytest.raises(ValueError):
        registry.predict("signal", {"request_id": "invalid", "rows": rows})
    with registry.db.transaction() as db:
        assert db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0] == 0


def test_timeout_is_recorded_without_receipt_and_retry_is_safe(registry):
    clock = iter([0.0, 0.002])
    registry.clock = lambda: next(clock)
    with pytest.raises(Deadline):
        registry.predict("signal", {"request_id": "timeout", "rows": [{"x": 1}], "timeout_ms": 1})
    with registry.db.transaction() as db:
        assert db.execute("SELECT COUNT(*) FROM receipts").fetchone()[0] == 0
    assert Registry(registry.root).predict("signal", {"request_id": "timeout", "rows": [{"x": 1}]})[
        "outputs"
    ] == [{"value": 3}]


@pytest.mark.parametrize(
    "changes",
    [
        {"format": "pickle"},
        {"weights": [True]},
        {"weights": []},
        {"features": [{"name": "x", "scale": 0.0}]},
        {"labels": ["same", "same"]},
        {"training_digest": "invalid"},
    ],
)
def test_incompatible_or_unsafe_artifacts_are_rejected(changes):
    value = artifact()
    value.update(changes)
    with pytest.raises(ValueError):
        Model.model_validate(value)


def test_real_asgi_authentication_bounds_and_error_redaction(registry):
    key = initialize_token(registry.root)
    token = read_token(key)
    headers = {"Authorization": "Bearer " + token}
    with TestClient(create_app(registry.root)) as client:
        assert client.get("/health").json()["component_id"] == 73
        assert client.get("/v1/models/signal").status_code == 401
        assert (
            client.get("/metrics", headers={"Authorization": "Bearer " + "x" * 43}).status_code
            == 401
        )
        assert client.get("/v1/models/signal", headers=headers).json()["revision"] == 1
        result = client.post(
            "/v1/predict/signal", headers=headers, json={"request_id": "api", "rows": [{"x": 3}]}
        )
        assert (
            result.json()["outputs"] == [{"value": 7}]
            and result.headers["cache-control"] == "no-store"
        )
        assert client.get("/metrics", headers=headers).json()["requests"][0]["count"] == 1
        assert (
            client.post(
                "/v1/predict/missing",
                headers=headers,
                json={"request_id": "missing", "rows": [{"x": 3}]},
            ).status_code
            == 404
        )
        response = client.post(
            "/v1/predict/signal",
            headers=headers,
            json={"request_id": "bad", "rows": [{"x": 3}], "password": "never-print-sensitive"},
        )
        assert response.status_code == 422 and "never-print-sensitive" not in response.text
        response = client.post("/v1/predict/signal", headers=headers, content=b"x" * 65_537)
        assert response.status_code == 413
    key.chmod(0o644)
    with pytest.raises(ComponentError):
        create_app(registry.root)


def test_cli_lifecycle_and_redacted_errors(tmp_path, monkeypatch, capsys):
    root = tmp_path / "cli"
    monkeypatch.setenv("MODEL_ROOT", str(root))
    path = tmp_path / "artifact.json"
    path.write_text(json.dumps(artifact()))
    for args in [
        ["init"],
        ["register", "--file", str(path)],
        ["deploy", "--name", "signal", "--version", "v1"],
        ["describe", "--name", "signal"],
        ["metrics"],
    ]:
        monkeypatch.setattr("sys.argv", ["ai-model-serving", *args])
        main()
        assert capsys.readouterr().out
    path.write_text('{"password":"never-print-sensitive"}')
    monkeypatch.setattr("sys.argv", ["ai-model-serving", "register", "--file", str(path)])
    with pytest.raises(SystemExit):
        main()
    assert "never-print-sensitive" not in capsys.readouterr().err
    with pytest.raises(OSError):
        initialize_token(root)
