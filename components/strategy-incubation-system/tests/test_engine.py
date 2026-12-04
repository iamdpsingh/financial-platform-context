from datetime import timedelta

import pytest

from platform_incubator.engine import Incubator


def test_sequential_fresh_gates_failure_expiry_live_block_and_rollback(example, tmp_path, clock):
    values, now = clock
    s = Incubator(tmp_path / "state", now)
    sha = s.handle(example)["result"]["strategy_sha256"]

    def promote(stage, identity):
        return s.handle(
            {"action": "promote", "id": identity, "candidate_id": "demo", "stage": stage}
        )

    def evidence(kind, passed=True):
        return {
            "action": "evidence",
            "id": kind + str(passed) + now().isoformat(),
            "candidate_id": "demo",
            "evidence": {
                "kind": kind,
                "strategy_sha256": sha,
                "passed": passed,
                "observed_at": now().isoformat(),
                "reference": "synthetic result",
            },
        }

    with pytest.raises(ValueError):
        promote("verified", "missing")
    for stage, kind in [
        ("verified", "verification"),
        ("validated", "validation"),
        ("paper", "risk"),
    ]:
        s.handle(evidence(kind))
        assert promote(stage, "promote-" + stage)["result"]["stage"] == stage
    assert (
        Incubator(tmp_path / "state", now).handle({"action": "snapshot"})["state"]["candidates"][
            "demo"
        ]["stage"]
        == "paper"
    )
    with pytest.raises(ValueError):
        promote("live", "live")
    s.handle(
        {"action": "rollback", "id": "rollback", "candidate_id": "demo", "reason": "new result"}
    )
    with pytest.raises(ValueError):
        promote("verified", "requires-new-evidence")
    s.handle(evidence("verification", False))
    with pytest.raises(ValueError):
        promote("verified", "failed-validation")
    assert s.handle(evidence("verification", True))["duplicate"]
    with pytest.raises(ValueError):
        promote("verified", "historical-receipt-is-not-new-evidence")
    conflict = evidence("verification", True)
    conflict["id"] = "new-conflicting-evidence"
    with pytest.raises(ValueError):
        s.handle(conflict)
    values[0] += timedelta(seconds=1)
    s.handle(evidence("verification", True))
    values[0] += timedelta(hours=2)
    with pytest.raises(ValueError):
        promote("verified", "stale")
    with pytest.raises(ValueError):
        s.handle({**example, "id": "duplicate"})
    with pytest.raises(ValueError):
        s.handle({"action": "unsupported", "id": "u", "candidate_id": "demo"})
    bad = evidence("risk")
    bad["evidence"]["strategy_sha256"] = "wrong"
    with pytest.raises(ValueError):
        s.handle(bad)
