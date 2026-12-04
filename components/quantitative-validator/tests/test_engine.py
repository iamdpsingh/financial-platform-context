from datetime import date, timedelta

import pytest

from platform_validator.common import digest
from platform_validator.engine import Validator


def data():
    start = date(2026, 10, 1)
    return [
        {
            "date": (start + timedelta(days=i)).isoformat(),
            "strategy_net_return": "0.02" if i % 2 else "0.01",
            "baseline_return": "0",
        }
        for i in range(20)
    ]


def register(s, now, observations, family=1):
    c = {
        "action": "register",
        "id": "register",
        "plan_id": "demo",
        "strategy_sha256": "a" * 64,
        "holdout_sha256": digest(observations),
        "holdout_available_at": (now() + timedelta(seconds=2)).isoformat(),
        "training_end": "2026-09-30",
        "family_size": family,
        "alpha": ".05",
    }
    s.handle(c)
    return c


def test_preregistered_hash_maturity_ttest_and_unseen_trial_limits(tmp_path, clock):
    values, now = clock
    s = Validator(tmp_path / "state", now)
    observations = data()
    c = register(s, now, observations)
    evaluate = {"action": "evaluate", "id": "eval", "plan_id": "demo", "observations": observations}
    with pytest.raises(ValueError):
        s.handle(evaluate)
    with pytest.raises(ValueError):
        s.handle({**c, "id": "reuse", "plan_id": "reuse"})
    values[0] += timedelta(seconds=3)
    bad = [dict(v) for v in observations]
    bad[0]["strategy_net_return"] = ".1"
    with pytest.raises(ValueError):
        s.handle({**evaluate, "id": "tampered", "observations": bad})
    out = s.handle(evaluate)["result"]
    assert (
        out["passed"]
        and out["sample_size"] == 20
        and abs(out["mean_excess"] - 0.015) < 1e-12
        and out["adjusted_p_value"] < 0.001
    )
    assert out["simultaneous_mean_interval"][0] < 0.015 < out["simultaneous_mean_interval"][1]
    assert Validator(tmp_path / "state", now).handle(evaluate)["duplicate"]
    with pytest.raises(ValueError):
        s.handle({**evaluate, "id": "second"})
    other = Validator(tmp_path / "family", now)
    register(other, now, observations, 1000)
    values[0] += timedelta(seconds=3)
    adjusted = other.handle(evaluate)["result"]
    assert abs(adjusted["adjusted_p_value"] - out["adjusted_p_value"] * 1000) < 1e-12


@pytest.mark.parametrize(
    "mode", ["constant", "short", "overlap", "future", "unordered", "bad_digest"]
)
def test_invalid_or_uninformative_holdouts(tmp_path, clock, mode):
    values, now = clock
    s = Validator(tmp_path / "state", now)
    observations = data()
    if mode == "constant":
        for v in observations:
            v["strategy_net_return"] = "0"
    if mode == "short":
        observations = observations[:5]
    if mode == "overlap":
        observations[0]["date"] = "2026-09-30"
    if mode == "future":
        observations[-1]["date"] = "2099-01-01"
    if mode == "unordered":
        observations.reverse()
    if mode == "bad_digest":
        with pytest.raises(ValueError):
            s.handle(
                {
                    "action": "register",
                    "id": "bad",
                    "plan_id": "bad",
                    "strategy_sha256": "bad",
                    "holdout_sha256": "a" * 64,
                    "holdout_available_at": now().isoformat(),
                    "training_end": "2026-01-01",
                    "family_size": 1,
                    "alpha": ".05",
                }
            )
        return
    register(s, now, observations)
    values[0] += timedelta(seconds=3)
    if mode == "constant":
        assert not s.handle(
            {
                "action": "evaluate",
                "id": "evaluate",
                "plan_id": "demo",
                "observations": observations,
            }
        )["result"]["passed"]
    else:
        with pytest.raises(ValueError):
            s.handle(
                {
                    "action": "evaluate",
                    "id": "evaluate",
                    "plan_id": "demo",
                    "observations": observations,
                }
            )
