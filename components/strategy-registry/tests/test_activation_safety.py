"""Regression checks for activation eligibility after an earlier paper promotion."""

from datetime import timedelta

import pytest

from platform_registry.engine import Registry


def paper_ready(example, tmp_path, clock):
    values, now = clock
    service = Registry(tmp_path / "registry", now)
    sha = service.handle(example)["result"]["strategy_sha256"]
    for stage, kind in [
        ("verified", "verification"),
        ("validated", "validation"),
        ("paper", "paper"),
    ]:
        service.handle(
            {
                "action": "evidence",
                "id": "e-" + kind,
                "name": "demo",
                "version": 1,
                "evidence": {
                    "kind": kind,
                    "strategy_sha256": sha,
                    "passed": True,
                    "observed_at": now().isoformat(),
                    "reference": "synthetic passing result",
                },
            }
        )
        service.handle(
            {"action": "promote", "id": "p-" + stage, "name": "demo", "version": 1, "stage": stage}
        )
    return service, sha, values, now


def test_expired_evidence_cannot_activate_a_previously_promoted_version(example, tmp_path, clock):
    service, _, values, _ = paper_ready(example, tmp_path, clock)
    values[0] += timedelta(days=2)
    with pytest.raises(ValueError, match="fresh|eligible|evidence"):
        service.handle(
            {
                "action": "activate",
                "id": "expired",
                "name": "demo",
                "version": 1,
                "reason": "must recheck current eligibility",
            }
        )
    assert service.store.snapshot()["state"]["active"] is None


def test_new_failed_evidence_deactivates_and_blocks_reactivation(example, tmp_path, clock):
    service, sha, values, now = paper_ready(example, tmp_path, clock)
    service.handle(
        {
            "action": "activate",
            "id": "active",
            "name": "demo",
            "version": 1,
            "reason": "fresh paper readiness",
        }
    )
    values[0] += timedelta(seconds=1)
    service.handle(
        {
            "action": "evidence",
            "id": "failed-review",
            "name": "demo",
            "version": 1,
            "evidence": {
                "kind": "validation",
                "strategy_sha256": sha,
                "passed": False,
                "observed_at": now().isoformat(),
                "reference": "new independent failure",
            },
        }
    )
    assert service.store.snapshot()["state"]["active"] is None
    with pytest.raises(ValueError, match="fresh|eligible|evidence"):
        service.handle(
            {
                "action": "activate",
                "id": "reactivate",
                "name": "demo",
                "version": 1,
                "reason": "must not reuse stale promotion",
            }
        )


def test_snapshot_distinguishes_expired_historical_activation(example, tmp_path, clock):
    service, _, values, _ = paper_ready(example, tmp_path, clock)
    service.handle(
        {
            "action": "activate",
            "id": "active",
            "name": "demo",
            "version": 1,
            "reason": "fresh gates",
        }
    )
    assert service.handle({"action": "snapshot"})["effective_active"] == "demo:1"
    values[0] += timedelta(days=2)
    snapshot = service.handle({"action": "snapshot"})
    assert snapshot["effective_active"] is None
    assert (
        snapshot["state"]["active"] == "demo:1"
    )  # Preserve the historical event, not a current authorization.
