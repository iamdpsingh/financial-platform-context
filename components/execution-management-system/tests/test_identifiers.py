from datetime import timedelta

from platform_execution.engine import Execution


def test_generated_child_identifier_is_bounded_for_a_maximum_length_parent(
    example, tmp_path, clock
):
    _, now = clock
    service = Execution(tmp_path / "execution", now)
    parent = "p" * 256
    example.update(parent_id=parent, quantity=1, slices=1)
    created = service.handle(example)["result"]
    identity = created.get("first_child_id", parent + ":0")
    response = service.handle(
        {
            "action": "dispatch",
            "id": "dispatch",
            "parent_id": parent,
            "quote": {
                "symbol": "SYN",
                "bid": "100",
                "ask": "101",
                "available_at": now().isoformat(),
            },
            "risk": {
                "approved": True,
                "order_id": identity,
                "symbol": "SYN",
                "side": "buy",
                "quantity": 1,
                "limit_price": "120",
                "observed_at": now().isoformat(),
                "expires_at": (now() + timedelta(seconds=2)).isoformat(),
                "reference": "synthetic approval",
            },
        }
    )["result"]
    assert len(response["id"]) <= 256
    assert response["id"] == identity
    assert (
        service.handle({"action": "snapshot"})["state"]["children"][identity]["parent_id"] == parent
    )
