import pytest

from platform_lab.common import digest
from platform_lab.engine import Lab
from platform_lab.protocol import specification


def test_content_pins_reproducibility_failure_capture_and_isolation(tmp_path, clock, spec, history):
    _, now = clock
    root = tmp_path / "lab"
    s = Lab(root, now)
    art = {"schema": "safe-strategy-v1", "spec": spec, "spec_sha256": specification(spec)}

    def put(identity, kind, body):
        return s.handle({"action": "put", "id": identity, "kind": kind, "body": body})["result"][
            "sha256"
        ]

    a = put("a", "artifact", art)
    d = put("d", "dataset", history)
    assert a == digest(art) and d == digest(history)
    run = {
        "action": "run",
        "id": "run",
        "artifact_sha256": a,
        "dataset_sha256": d,
        "decision_at": now().isoformat(),
        "position": 0,
    }
    first = s.handle(run)
    assert (
        first["result"]["status"] == "succeeded"
        and first["result"]["result"]["order"]["quantity"] == 2
    )
    assert Lab(root, now).handle(run)["duplicate"]
    assert (
        s.handle({**run, "id": "rerun"})["result"]["result_sha256"]
        == first["result"]["result_sha256"]
    )
    failed = s.handle({**run, "id": "failed", "dataset_sha256": "missing"})
    assert (
        failed["result"]["status"] == "failed"
        and "failed" in s.handle({"action": "snapshot"})["state"]["runs"]
    )
    assert Lab(tmp_path / "isolated", now).handle({"action": "snapshot"})["state"]["objects"] == {}
    with pytest.raises(ValueError):
        s.handle({"action": "put", "id": "bad", "kind": "code", "body": "x"})
    with pytest.raises(ValueError):
        s.handle({"action": "unsupported", "id": "bad2"})


def test_artifact_kind_and_integrity_errors(tmp_path, clock, spec):
    _, now = clock
    s = Lab(tmp_path / "lab", now)
    art = {"schema": "safe-strategy-v1", "spec": spec, "spec_sha256": specification(spec)}
    s.handle({"action": "put", "id": "one", "kind": "dataset", "body": art})
    with pytest.raises(ValueError):
        s.handle({"action": "put", "id": "two", "kind": "artifact", "body": art})
    with pytest.raises(ValueError):
        s.handle({"action": "put", "id": "large", "kind": "dataset", "body": "x" * 33000})
