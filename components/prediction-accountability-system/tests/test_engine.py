from datetime import UTC, datetime
from decimal import Decimal

import pytest

from platform_accountability.engine import Accountability, analyze


def system(tmp_path):
    time = {"now": datetime(2026, 1, 1, tzinfo=UTC)}
    return Accountability(tmp_path / "accountability", clock=lambda: time["now"]), time


def test_preregister_maturity_revisions_and_restart(example, tmp_path):
    s, t = system(tmp_path)
    f = example["forecast"]
    f["target_at"] = "2026-01-02T00:00:00Z"
    assert not s.register(f)["duplicate"] and s.register(f)["duplicate"]
    assert s.score("2026-01-01T00:00:00Z", "first")["forecasts"][0]["state"] == "pending"
    t["now"] = datetime(2026, 1, 3, tzinfo=UTC)
    assert s.score(t["now"].isoformat(), "first")["forecasts"][0]["state"] == "missing_outcome"
    o = {
        "id": "o1",
        "forecast_id": "f1",
        "observed_at": f["target_at"],
        "available_at": "2026-01-02T12:00:00Z",
        "value": "11",
        "citation": "synthetic observed target",
    }
    s.outcome(o)
    first = s.score(t["now"].isoformat(), "first")["forecasts"][0]
    assert (
        first["absolute_error"] == "1"
        and first["interval_covered"]
        and first["brier_score"] is None
    )
    assert s.score("2026-01-02T13:00:00Z", "first")["forecasts"][0]["state"] == "missing_outcome"
    t["now"] = datetime(2026, 1, 4, tzinfo=UTC)
    s.outcome({**o, "id": "o2", "available_at": "2026-01-04T00:00:00Z", "value": "14"})
    assert (
        s.score(t["now"].isoformat(), "first")["forecasts"][0]["absolute_error"] == "1"
        and s.score(t["now"].isoformat(), "latest")["forecasts"][0]["absolute_error"] == "4"
    )
    reopened = Accountability(tmp_path / "accountability", clock=lambda: t["now"])
    assert reopened.register(f)["duplicate"]
    with pytest.raises(ValueError):
        s.register({**f, "value": "9"})


def test_binary_brier_and_invalid_outcomes(example, tmp_path):
    s, t = system(tmp_path)
    f = {
        **example["forecast"],
        "kind": "binary",
        "value": ".8",
        "lower": None,
        "upper": None,
        "target_at": "2026-01-02T00:00:00Z",
    }
    s.register(f)
    o = {
        "id": "o1",
        "forecast_id": "f1",
        "observed_at": f["target_at"],
        "available_at": "2026-01-02T00:00:00Z",
        "value": "1",
        "citation": "synthetic binary outcome",
    }
    with pytest.raises(ValueError):
        s.outcome(o)
    t["now"] = datetime(2026, 1, 3, tzinfo=UTC)
    s.outcome(o)
    assert Decimal(
        s.score(t["now"].isoformat(), "first")["forecasts"][0]["brier_score"]
    ) == Decimal(".04")
    for bad in [
        {**o, "value": "2"},
        {**o, "forecast_id": "unknown"},
        {**o, "observed_at": "2026-01-01T00:00:00Z"},
        {**o, "available_at": "2030-01-01T00:00:00Z"},
    ]:
        with pytest.raises(ValueError):
            s.outcome(bad)
    s.outcome({**o, "id": "ambiguous"})
    with pytest.raises(ValueError):
        s.score(t["now"].isoformat(), "first")


def test_registration_and_scoring_guards(example, tmp_path):
    s, t = system(tmp_path)
    for change in [
        {"kind": "unknown"},
        {"kind": "binary", "value": "2"},
        {"upper": None},
        {"lower": "20"},
        {"target_at": "2025-01-01T00:00:00Z"},
    ]:
        with pytest.raises(ValueError):
            s.register({**example["forecast"], **change})
    with pytest.raises(ValueError):
        s.score("2026-01-01T00:00:00Z", "guess")
    with pytest.raises(ValueError):
        s.score("2030-01-01T00:00:00Z", "first")
    with pytest.raises(ValueError):
        analyze({"action": "bad"})
    assert analyze(example)["id"] == "f1"
    assert (
        analyze(
            {
                "action": "score",
                "known_at": datetime.now(UTC).isoformat(),
                "outcome_revision_policy": "first",
            }
        )["forecasts"][0]["state"]
        == "pending"
    )


def test_registration_deadline_after_lock_and_concurrent_retries(example, tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    s, t = system(tmp_path)
    f = {**example["forecast"], "target_at": "2026-01-02T00:00:00Z"}
    barrier = Barrier(2)
    original = s.journal.append

    def synchronized(*args, **kwargs):
        barrier.wait(timeout=5)
        return original(*args, **kwargs)

    s.journal.append = synchronized
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: s.register(f), range(2)))
    assert (
        sum(not r["duplicate"] for r in results) == 1
        and len(s.journal.known("2026-01-03T00:00:00Z")) == 1
    )
    t["now"] = datetime(2026, 1, 3, tzinfo=UTC)
    s.journal.append = original
    with pytest.raises(ValueError):
        s.journal.append(
            [{"id": "late", "available_at": "2026-01-01T00:00:00Z", "payload": {}}],
            deadline="2026-01-02T00:00:00Z",
        )

    # A storage failure is not hidden as a successful retry.
    def failure(*args, **kwargs):
        raise ValueError("storage rejected")

    s.journal.append = failure
    with pytest.raises(ValueError):
        s.register({**f, "id": "new", "target_at": "2026-01-05T00:00:00Z"})
