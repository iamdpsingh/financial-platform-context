from datetime import timedelta

import pytest

from platform_registry.engine import Registry


def test_immutable_versions_roles_promotions_activation_and_retirement(example, tmp_path, clock):
    values, now = clock
    root = tmp_path / "registry"
    s = Registry(root, now)
    registered = s.handle(example)["result"]
    sha = registered["strategy_sha256"]
    with pytest.raises(ValueError):
        s.handle({**example, "id": "other"})
    for principal, role in [
        ("reader", "viewer"),
        ("reviewer", "reviewer"),
        ("author", "researcher"),
    ]:
        s.handle({"action": "grant", "id": "g" + principal, "principal": principal, "role": role})
    for principal in ["reader", "reviewer", "intruder"]:
        with pytest.raises(ValueError):
            Registry(root, now, principal).handle(example)
    assert Registry(root, now, "reader").handle({"action": "snapshot"})["state"]["versions"]
    for stage, kind in [
        ("verified", "verification"),
        ("validated", "validation"),
        ("paper", "paper"),
    ]:
        with pytest.raises(ValueError):
            s.handle(
                {
                    "action": "promote",
                    "id": "bad" + stage,
                    "name": "demo",
                    "version": 1,
                    "stage": stage,
                }
            )
        e = {
            "kind": kind,
            "strategy_sha256": sha,
            "passed": True,
            "observed_at": now().isoformat(),
            "reference": "synthetic independent result",
        }
        Registry(root, now, "reviewer").handle(
            {"action": "evidence", "id": "e" + kind, "name": "demo", "version": 1, "evidence": e}
        )
        assert (
            s.handle(
                {
                    "action": "promote",
                    "id": "p" + stage,
                    "name": "demo",
                    "version": 1,
                    "stage": stage,
                }
            )["result"]["stage"]
            == stage
        )
    s.handle(
        {"action": "activate", "id": "active", "name": "demo", "version": 1, "reason": "paper only"}
    )
    assert Registry(root, now).handle({"action": "snapshot"})["state"]["active"] == "demo:1"
    s.handle(
        {
            "action": "retire",
            "id": "retire",
            "name": "demo",
            "version": 1,
            "reason": "rollback to inactive",
        }
    )
    assert s.handle({"action": "snapshot"})["state"]["active"] is None
    s.handle({"action": "grant", "id": "revoke", "principal": "reader", "role": "revoked"})
    with pytest.raises(ValueError):
        Registry(root, now, "reader").handle({"action": "snapshot"})
    values[0] += timedelta(days=2)
    with pytest.raises(ValueError):
        s.handle({"action": "evidence", "id": "stale", "name": "demo", "version": 1, "evidence": e})


def test_rejections_and_new_failed_evidence_blocks_old_success(example, tmp_path, clock):
    values, now = clock
    s = Registry(tmp_path / "registry", now)
    sha = s.handle(example)["result"]["strategy_sha256"]
    with pytest.raises(ValueError):
        s.handle({"action": "grant", "id": "badgrant", "principal": "owner", "role": "viewer"})
    with pytest.raises(ValueError):
        s.handle(
            {
                "action": "activate",
                "id": "badactivate",
                "name": "demo",
                "version": 1,
                "reason": "premature",
            }
        )
    e = {
        "kind": "verification",
        "strategy_sha256": sha,
        "passed": True,
        "observed_at": now().isoformat(),
        "reference": "one",
    }
    s.handle({"action": "evidence", "id": "first", "name": "demo", "version": 1, "evidence": e})
    with pytest.raises(ValueError):
        s.handle(
            {
                "action": "evidence",
                "id": "conflict",
                "name": "demo",
                "version": 1,
                "evidence": {**e, "passed": False},
            }
        )
    values[0] += timedelta(seconds=1)
    e = {**e, "passed": False, "observed_at": now().isoformat()}
    s.handle({"action": "evidence", "id": "failed", "name": "demo", "version": 1, "evidence": e})
    with pytest.raises(ValueError):
        s.handle(
            {
                "action": "promote",
                "id": "blocked",
                "name": "demo",
                "version": 1,
                "stage": "verified",
            }
        )
    with pytest.raises(ValueError):
        s.handle({"action": "promote", "id": "live", "name": "demo", "version": 1, "stage": "live"})
    for command in [
        {
            "action": "evidence",
            "id": "badsha",
            "name": "demo",
            "version": 1,
            "evidence": {**e, "strategy_sha256": "wrong"},
        },
        {"action": "retire", "id": "missing", "name": "other", "version": 1, "reason": "bad"},
        {"action": "unsupported", "id": "u", "name": "demo", "version": 1},
    ]:
        with pytest.raises(ValueError):
            s.handle(command)
