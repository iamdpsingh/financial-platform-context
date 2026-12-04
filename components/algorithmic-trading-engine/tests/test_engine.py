from datetime import timedelta

import pytest

from platform_algo.common import digest
from platform_algo.engine import Algo
from platform_algo.protocol import specification


def setup(tmp_path, clock, spec):
    values, now = clock
    s = Algo(tmp_path / "state", now)
    art = {"schema": "safe-strategy-v1", "spec": spec, "spec_sha256": specification(spec)}
    cfg = {
        "action": "configure",
        "id": "config",
        "artifact": art,
        "validation": {
            "strategy_sha256": digest(art),
            "passed": True,
            "observed_at": now().isoformat(),
            "reference": "synthetic independent validator result",
        },
    }
    s.handle(cfg)
    return s, cfg


def event(cfg, history, now, bar="bar"):
    return {
        "action": "event",
        "id": "event-" + bar,
        "bar_id": bar,
        "history": history,
        "decision_at": now().isoformat(),
        "quote": {"symbol": "SYN", "price": "120", "available_at": now().isoformat()},
        "risk": {
            "approved": True,
            "order_id": digest({"strategy": digest(cfg["artifact"]), "bar": bar}),
            "symbol": "SYN",
            "side": "buy",
            "quantity": 2,
            "limit_price": "120",
            "observed_at": now().isoformat(),
            "expires_at": (now() + timedelta(seconds=2)).isoformat(),
            "reference": "synthetic risk admission",
        },
    }


def test_restart_event_replay_partial_ack_pending_kill_and_conflicts(
    tmp_path, clock, spec, history
):
    values, now = clock
    s, cfg = setup(tmp_path, clock, spec)
    c = event(cfg, history, now)
    out = s.handle(c)["result"]
    identity = out["intent"]["id"]
    assert out["intent"]["quantity"] == 2 and s.handle(c)["duplicate"]
    assert (
        Algo(tmp_path / "state", now).handle({**c, "id": "event-replay"})["result"]["intent"]["id"]
        == identity
    )
    with pytest.raises(ValueError):
        s.handle({**c, "id": "different", "history": history[:1]})
    with pytest.raises(ValueError):
        s.handle(event(cfg, history, now, "new-pending"))
    ack = {
        "action": "ack",
        "id": "ack1",
        "intent_id": identity,
        "fill": {"id": "f1", "quantity": 1, "timestamp": now().isoformat()},
    }
    assert s.handle(ack)["result"]["position"] == 1
    assert s.handle({**ack, "id": "dedup-ack"})["result"]["duplicate_execution"]
    with pytest.raises(ValueError):
        s.handle(
            {
                **ack,
                "id": "badfill",
                "fill": {"id": "f1", "quantity": 2, "timestamp": now().isoformat()},
            }
        )
    s.handle(
        {**ack, "id": "ack2", "fill": {"id": "f2", "quantity": 1, "timestamp": now().isoformat()}}
    )
    values[0] += timedelta(seconds=1)
    flat = s.handle(event(cfg, history, now, "no-order"))["result"]
    assert flat["intent"] is None
    s.handle({"action": "kill", "id": "kill", "reason": "halt"})
    with pytest.raises(ValueError):
        s.handle(event(cfg, history, now, "post-kill"))


def test_failed_configuration_risk_denial_clock_and_limits(tmp_path, clock, spec, history):
    values, now = clock
    s, cfg = setup(tmp_path, clock, spec)
    with pytest.raises(ValueError):
        s.handle({**cfg, "id": "reconfigure"})
    denied = event(cfg, history, now)
    denied["risk"]["approved"] = False
    with pytest.raises(ValueError):
        s.handle(denied)
    stale = event(cfg, history, now)
    stale["quote"]["available_at"] = "2020-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        s.handle(stale)
    bad = event(cfg, history, now)
    bad["decision_at"] = "2020-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        s.handle(bad)
    out = s.handle(event(cfg, history, now))["result"]
    with pytest.raises(ValueError):
        s.handle(
            {
                "action": "ack",
                "id": "futurefill",
                "intent_id": out["intent"]["id"],
                "fill": {"id": "f", "quantity": 1, "timestamp": "2099-01-01T00:00:00Z"},
            }
        )
    with pytest.raises(ValueError):
        s.handle({"action": "unsupported", "id": "bad"})
    unconfigured = Algo(tmp_path / "empty", now)
    with pytest.raises(ValueError):
        unconfigured.handle({"action": "kill", "id": "before", "reason": "no config"})
    failed = {**cfg, "id": "failed", "validation": {**cfg["validation"], "passed": False}}
    with pytest.raises(ValueError):
        unconfigured.handle(failed)
