from datetime import timedelta
from decimal import Decimal

import pytest

from platform_execution.engine import Execution


def dispatch(now, child="parent:0"):
    return {
        "action": "dispatch",
        "id": "dispatch-" + child,
        "parent_id": "parent",
        "quote": {"symbol": "SYN", "bid": "109", "ask": "110", "available_at": now().isoformat()},
        "risk": {
            "approved": True,
            "order_id": child,
            "symbol": "SYN",
            "side": "buy",
            "quantity": 2,
            "limit_price": "120",
            "observed_at": now().isoformat(),
            "expires_at": (now() + timedelta(seconds=2)).isoformat(),
            "reference": "synthetic risk receipt",
        },
    }


def test_slices_partial_ack_retry_restart_and_cancel(example, tmp_path, clock):
    values, now = clock
    s = Execution(tmp_path / "state", now)
    example["quantity"] = 3
    s.handle(example)
    first = s.handle(dispatch(now))
    assert first["result"]["quantity"] == 2
    assert Execution(tmp_path / "state", now).handle(dispatch(now))["duplicate"]
    fill = {"id": "f1", "quantity": 1, "price": "110", "fee": ".11", "timestamp": now().isoformat()}
    c = {"action": "ack", "id": "ack", "child_id": "parent:0", "fill": fill}
    out = s.handle(c)["result"]
    assert out["status"] == "partial" and Decimal(out["signed_slippage"]) == Decimal(".5")
    assert s.handle({**c, "id": "ack-again"})["result"]["duplicate_execution"]
    with pytest.raises(ValueError):
        s.handle({**c, "id": "conflict", "fill": {**fill, "price": "109"}})
    s.handle({**c, "id": "ack2", "fill": {**fill, "id": "f2"}})
    assert s.handle(dispatch(now, "parent:1"))["result"]["quantity"] == 1
    with pytest.raises(ValueError):
        s.handle(dispatch(now, "parent:2"))
    s.handle({"action": "cancel", "id": "cancel", "parent_id": "parent", "reason": "stop residual"})
    with pytest.raises(ValueError):
        s.handle({**dispatch(now), "id": "new"})


def test_due_stale_denied_wrong_asset_limits_and_rollback(example, tmp_path, clock):
    values, now = clock
    s = Execution(tmp_path / "state", now)
    example["start_at"] = (now() + timedelta(seconds=1)).isoformat()
    s.handle(example)
    with pytest.raises(ValueError):
        s.handle(dispatch(now))
    values[0] += timedelta(seconds=1)
    for edit in [
        lambda c: c["quote"].update(available_at="2020-01-01T00:00:00Z"),
        lambda c: c["quote"].update(symbol="other"),
        lambda c: c["risk"].update(approved=False),
        lambda c: c["risk"].update(order_id="wrong"),
        lambda c: c["risk"].update(limit_price="119"),
        lambda c: c["risk"].update(expires_at=now().isoformat()),
    ]:
        command = dispatch(now)
        edit(command)
        with pytest.raises(ValueError):
            s.handle(command)
        assert s.store.snapshot()["state"]["parents"]["parent"]["next"] == 0
    s.handle(dispatch(now))
    for price, ts in [("121", now().isoformat()), ("110", "2020-01-01T00:00:00Z")]:
        with pytest.raises(ValueError):
            s.handle(
                {
                    "action": "ack",
                    "id": "bad" + price + ts,
                    "child_id": "parent:0",
                    "fill": {
                        "id": "bad",
                        "quantity": 1,
                        "price": price,
                        "fee": "0",
                        "timestamp": ts,
                    },
                }
            )
    with pytest.raises(ValueError):
        s.handle({**example, "id": "duplicate"})
    with pytest.raises(ValueError):
        s.handle({"action": "unknown", "id": "unsupported"})
