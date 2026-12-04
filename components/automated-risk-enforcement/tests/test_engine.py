from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest

from platform_enforcement.engine import Enforcement, analyze


def setup(example, tmp_path):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    system = Enforcement(tmp_path / "risk", clock=lambda: now)
    system.store.apply(example, system.transition)
    system.store.apply({"id": "health", "action": "health", "connected": True}, system.transition)
    risk = {"equity": "1000", "peak_equity": "1000", "positions": [], "timestamp": now.isoformat()}
    system.store.apply({"id": "risk", "action": "risk_update", "risk": risk}, system.transition)
    return system, now, risk


def reserve(identity, now, **changes):
    order = {
        "order_id": identity,
        "symbol": "SYN",
        "side": "buy",
        "quantity": "10",
        "quote": {"price": "100", "timestamp": now.isoformat(), "available_at": now.isoformat()},
        "route": "simulation",
    }
    order.update(changes)
    return {"id": "reserve" + identity, "action": "reserve", "order": order}


def test_atomic_concurrent_reservations_cannot_overcommit(example, tmp_path):
    s, now, risk = setup(example, tmp_path)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(lambda i: s.store.apply(reserve(i, now), s.transition), ["one", "two"])
        )
    assert sum(r["result"]["approved"] for r in results) == 1
    assert "gross_notional" in next(
        r["result"]["reasons"] for r in results if not r["result"]["approved"]
    )
    approved = next(r["result"]["order_id"] for r in results if r["result"]["approved"])
    assert s.store.apply(reserve(approved, now), s.transition)["duplicate"]
    s.store.apply({"id": "release", "action": "release", "order_id": approved}, s.transition)
    assert s.store.apply(reserve("next", now), s.transition)["result"]["approved"]
    with pytest.raises(ValueError):
        s.store.apply({"id": "again", "action": "release", "order_id": approved}, s.transition)


def test_kill_disconnect_drawdown_stale_and_controlled_reset(example, tmp_path):
    s, now, risk = setup(example, tmp_path)

    def apply(c):
        return s.store.apply(c, s.transition)

    apply({"id": "off", "action": "health", "connected": False})
    assert not apply(reserve("denied", now))["result"]["approved"]
    apply({"id": "on", "action": "health", "connected": True})
    with pytest.raises(ValueError):
        apply({"id": "blind", "action": "reset"})
    rev = s.store.snapshot()["revision"]
    assert not apply({"id": "reset", "action": "reset", "expected_revision": rev})["result"]["kill"]
    stale = reserve("old", now)
    stale["order"]["quote"]["timestamp"] = (now - timedelta(seconds=61)).isoformat()
    assert "stale_or_future_quote" in apply(stale)["result"]["reasons"]
    risk["equity"] = "900"
    apply({"id": "drawdown", "action": "risk_update", "risk": risk})
    assert s.store.snapshot()["state"]["kill"]
    with pytest.raises(ValueError):
        apply(
            {
                "id": "reset_bad",
                "action": "reset",
                "expected_revision": s.store.snapshot()["revision"],
            }
        )
    risk["equity"] = "1000"
    apply({"id": "recovered", "action": "risk_update", "risk": risk})
    apply({"id": "reset2", "action": "reset", "expected_revision": s.store.snapshot()["revision"]})
    apply({"id": "manual", "action": "kill", "reason": "operator stop"})
    assert not apply(reserve("stop", now))["result"]["approved"]


def test_rule_quote_capacity_position_and_fail_closed_guards(example, tmp_path):
    s, now, risk = setup(example, tmp_path)

    def apply(c):
        return s.store.apply(c, s.transition)

    assert "route_denied" in apply(reserve("live", now, route="live"))["result"]["reasons"]
    assert "order_notional" in apply(reserve("large", now, quantity="11"))["result"]["reasons"]
    risk["positions"] = [{"symbol": "SYN", "quantity": "19", "mark": "1"}]
    apply({"id": "positions", "action": "risk_update", "risk": risk})
    assert "symbol_units" in apply(reserve("units", now, quantity="2"))["result"]["reasons"]
    risk["timestamp"] = (now - timedelta(seconds=61)).isoformat()
    apply({"id": "stale_risk", "action": "risk_update", "risk": risk})
    assert "risk_unavailable_or_unhealthy" in apply(reserve("stale", now))["result"]["reasons"]
    for bad in [
        {**example, "id": "changed", "rules": {**example["rules"], "max_order_notional": "2"}},
        {"id": "bool", "action": "health", "connected": "yes"},
        {"id": "riskbad", "action": "risk_update", "risk": {**risk, "equity": "2000"}},
        reserve("zero", now, quantity="0"),
        {"id": "bad", "action": "bad"},
    ]:
        with pytest.raises(ValueError):
            apply(bad)
    assert analyze(example)["result"]["configured"]
    assert analyze({"action": "snapshot"})["state"]["rules"]["route"] == "simulation"


def test_outstanding_order_count_no_false_netting_and_reset_guard(example, tmp_path):
    s, now, risk = setup(example, tmp_path)

    def apply(c):
        return s.store.apply(c, s.transition)

    risk["positions"] = [{"symbol": "SYN", "quantity": "19", "mark": "1"}]
    apply({"id": "held", "action": "risk_update", "risk": risk})
    sell = reserve("sell", now, side="sell", quantity="19")
    sell["order"]["quote"]["price"] = "1"
    assert apply(sell)["result"]["approved"]
    assert "symbol_units" in apply(reserve("buy2", now, quantity="2"))["result"]["reasons"]
    assert apply(reserve("buy1", now, quantity="1"))["result"]["approved"]
    tiny = reserve("third", now, side="sell", quantity="1")
    tiny["order"]["quote"]["price"] = "1"
    assert "open_order_count" in apply(tiny)["result"]["reasons"]
    with pytest.raises(ValueError):
        apply(
            {
                "id": "reset_open",
                "action": "reset",
                "expected_revision": s.store.snapshot()["revision"],
            }
        )


def test_partial_settlement_atomically_replaces_reserved_exposure(example, tmp_path):
    s, now, risk = setup(example, tmp_path)

    def apply(c):
        return s.store.apply(c, s.transition)

    assert apply(reserve("o", now))["result"]["approved"]
    report = {**risk, "positions": [{"symbol": "SYN", "quantity": "6", "mark": "100"}]}
    command = {
        "id": "partial",
        "action": "settle",
        "order_id": "o",
        "remaining_quantity": "4",
        "risk": report,
    }
    assert apply(command)["result"]["remaining_quantity"] == "4" and apply(command)["duplicate"]
    state = s.store.snapshot()["state"]
    assert (
        state["reservations"]["o"]["notional"] == "400"
        and state["risk"]["positions"][0]["quantity"] == "6"
    )
    assert "gross_notional" in apply(reserve("new", now, quantity="6"))["result"]["reasons"]
    with pytest.raises(ValueError):
        apply({**command, "id": "wrong_quantity", "remaining_quantity": "0"})
    assert s.store.snapshot()["state"]["reservations"]["o"]["quantity"] == "4"
    completed = {**report, "positions": [{"symbol": "SYN", "quantity": "10", "mark": "100"}]}
    apply({**command, "id": "complete", "remaining_quantity": "0", "risk": completed})
    assert s.store.snapshot()["state"]["reservations"]["o"]["status"] == "settled"
    with pytest.raises(ValueError):
        apply({**command, "id": "already_settled"})
