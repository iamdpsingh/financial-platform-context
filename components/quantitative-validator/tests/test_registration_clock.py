from datetime import UTC, datetime, timedelta

from platform_validator.engine import Validator


def test_registration_receipt_uses_one_lock_admission_timestamp(tmp_path):
    start = datetime(2026, 12, 4, tzinfo=UTC)
    ticks = iter([start, start + timedelta(microseconds=2), start + timedelta(microseconds=3)])
    service = Validator(tmp_path / "validator", lambda: next(ticks))
    available = start + timedelta(microseconds=1)
    receipt = service.handle(
        {
            "action": "register",
            "id": "registration",
            "plan_id": "plan",
            "strategy_sha256": "a" * 64,
            "holdout_sha256": "b" * 64,
            "holdout_available_at": available.isoformat(),
            "training_end": "2026-01-01",
            "family_size": 1,
            "alpha": ".05",
        }
    )
    recorded = service.store.snapshot()["state"]["plans"]["plan"]["registered_at"]
    assert datetime.fromisoformat(recorded.replace("Z", "+00:00")) < available
    assert receipt["result"]["registered_at"] == recorded
