import copy

import pytest

from platform_oms.engine import analyze


def event(action, identity=None, **extra):
    return {"id": identity or action, "action": action, "order_id": "o1", **extra}


def test_partial_cancel_fill_race_dedup_restart(example):
    analyze(example)
    analyze(event("submit"))
    analyze(event("request_cancel"))
    analyze(event("ack"))
    r = analyze(
        event(
            "fill",
            "fill1",
            execution={"execution_id": "e1", "quantity_lots": 2, "price_ticks": 100},
        )
    )
    assert r["result"]["state"] == "pending_cancel"
    analyze(event("cancel_ack"))
    r = analyze(
        event(
            "fill",
            "late_fill",
            execution={"execution_id": "e2", "quantity_lots": 1, "price_ticks": 99},
        )
    )
    assert r["result"]["state"] == "cancelled" and r["result"]["filled_lots"] == 3
    duplicate = analyze(
        event(
            "fill",
            "different_command",
            execution={"execution_id": "e2", "quantity_lots": 1, "price_ticks": 99},
        )
    )
    assert duplicate["result"]["filled_lots"] == 3
    r = analyze(
        event(
            "fill", "last", execution={"execution_id": "e3", "quantity_lots": 2, "price_ticks": 100}
        )
    )
    assert r["result"]["state"] == "filled"
    assert analyze({"action": "snapshot"})["state"]["orders"]["o1"]["filled_lots"] == 5


def test_reject_cancel_reject_and_illegal_transitions(example):
    analyze(example)
    for action in ["ack", "cancel_ack", "reject", "request_cancel", "cancel_reject"]:
        with pytest.raises(ValueError):
            analyze(event(action))
    analyze(event("submit"))
    analyze(event("ack"))
    analyze(event("request_cancel"))
    assert analyze(event("cancel_reject"))["result"]["state"] == "working"
    analyze(event("request_cancel", "cancel2"))
    analyze(
        event(
            "fill",
            "fill1",
            execution={"execution_id": "e1", "quantity_lots": 1, "price_ticks": 100},
        )
    )
    assert analyze(event("cancel_reject", "cancel_rejected2"))["result"]["state"] == "partial"
    for execution in [
        {"execution_id": "e1", "quantity_lots": 2, "price_ticks": 100},
        {"execution_id": "e2", "quantity_lots": 10, "price_ticks": 100},
        {"execution_id": "e3", "quantity_lots": 1, "price_ticks": 101},
    ]:
        with pytest.raises(ValueError):
            analyze(event("fill", execution["execution_id"] + "bad", execution=execution))
    with pytest.raises(ValueError):
        analyze(event("bad"))


def test_new_order_reject_and_live_route_denied(example):
    bad = copy.deepcopy(example)
    bad["order"]["venue"] = "live"
    with pytest.raises(ValueError):
        analyze(bad)
    analyze(example)
    analyze(event("submit"))
    assert analyze(event("reject"))["result"]["state"] == "rejected"
    with pytest.raises(ValueError):
        analyze({**example, "id": "different_create"})
    with pytest.raises(ValueError):
        analyze(
            event("fill", execution={"execution_id": "e", "quantity_lots": 1, "price_ticks": 100})
        )
