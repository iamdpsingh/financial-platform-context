"""Real CLI handoff at maximum accepted parent/order identifier lengths."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal


def verify_boundaries(call, fixture, root):
    paths = {
        "EXECUTION_ROOT": str(root / "boundary-execution"),
        "PAPER_ROOT": str(root / "boundary-paper"),
        "ENFORCEMENT_ROOT": str(root / "boundary-risk"),
    }

    def invoke(component, body):
        return call(component, body, overrides=paths)

    def at():
        return datetime.now(UTC).isoformat()

    invoke(59, fixture(59))
    invoke(59, {"action": "health", "id": "health", "connected": True})
    invoke(
        59,
        {
            "action": "risk_update",
            "id": "risk",
            "risk": {"equity": "1000", "peak_equity": "1000", "positions": [], "timestamp": at()},
        },
    )
    parent = "p" * 256
    creation = fixture(45)
    creation.update(parent_id=parent, quantity=1, slices=1, start_at=at())
    child_id = invoke(45, creation)["result"]["first_child_id"]
    assert len(child_id) <= 256 and child_id != parent + ":0"
    broker = fixture(48)
    broker["latency_ms"] = 0
    invoke(48, broker)

    for index, identity in enumerate([child_id, "o" * 256]):
        observed = at()
        admitted = invoke(
            59,
            {
                "action": "reserve",
                "id": "reserve-" + str(index),
                "order": {
                    "order_id": identity,
                    "symbol": "SYN",
                    "side": "buy",
                    "quantity": "1",
                    "quote": {"price": "120", "timestamp": observed, "available_at": observed},
                    "route": "simulation",
                },
            },
        )
        assert admitted["result"]["approved"]
        if index == 0:
            prepared = invoke(
                45,
                {
                    "action": "dispatch",
                    "id": "dispatch",
                    "parent_id": parent,
                    "quote": {"symbol": "SYN", "bid": "109", "ask": "110", "available_at": at()},
                    "risk": {
                        "approved": True,
                        "order_id": identity,
                        "symbol": "SYN",
                        "side": "buy",
                        "quantity": 1,
                        "limit_price": "120",
                        "observed_at": at(),
                        "expires_at": (datetime.now(UTC) + timedelta(seconds=5)).isoformat(),
                        "reference": "actual component 59 reservation",
                    },
                },
            )["result"]
            assert prepared["id"] == child_id and prepared["parent_id"] == parent
        order = {
            "id": identity,
            "symbol": "SYN",
            "side": "buy",
            "quantity": 1,
            "limit_price": "120",
            "route": "simulation",
        }
        invoke(48, {"action": "submit", "id": "submit-" + str(index), "order": order})
        observed = at()
        result = invoke(
            48,
            {
                "action": "tick",
                "id": "tick-" + str(index),
                "quote": {
                    "symbol": "SYN",
                    "bid": "109",
                    "ask": "110",
                    "bid_size": 1,
                    "ask_size": 1,
                    "timestamp": observed,
                    "available_at": observed,
                },
            },
        )["result"]
        fill = result["fills"][0]
        assert fill["order_id"] == identity and len(fill["id"]) <= 256
        if index == 0:
            invoke(
                45,
                {
                    "action": "ack",
                    "id": "ack",
                    "child_id": identity,
                    "fill": {k: v for k, v in fill.items() if k != "order_id"},
                },
            )
        normalized = {
            "execution_id": fill["id"],
            "order_id": identity,
            "symbol": "SYN",
            "currency": "USD",
            "side": "buy",
            "quantity": "1",
            "price": fill["price"],
            "fee": fill["fee"],
        }
        assert invoke(50, {"internal": [normalized], "external": [normalized], "tolerance": "0"})[
            "reconciled"
        ]
        equity = Decimal(result["cash"]) + Decimal(110) * (index + 1)
        invoke(
            59,
            {
                "action": "settle",
                "id": "settle-" + str(index),
                "order_id": identity,
                "remaining_quantity": "0",
                "risk": {
                    "equity": str(equity),
                    "peak_equity": "1000",
                    "positions": [{"symbol": "SYN", "quantity": str(index + 1), "mark": "110"}],
                    "timestamp": at(),
                },
            },
        )
    assert Decimal(result["cash"]) == Decimal("779.78")
