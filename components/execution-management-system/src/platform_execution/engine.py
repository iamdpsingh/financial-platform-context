"""Durable scheduled simulation intents and partial execution acknowledgements."""

from datetime import datetime, timedelta
from decimal import Decimal

from .common import digest, integer, num, obj, stamp, text
from .runtime import Runtime


def moment(value):
    return datetime.fromisoformat(stamp(value).replace("Z", "+00:00"))


def child_identity(parent, index):
    """Preserve readable IDs, hashing only when appending would exceed the contract."""
    text(parent)
    integer(index, 0, 499)
    readable = f"{parent}:{index}"
    return (
        readable
        if len(readable) <= 256
        else "child-sha256:" + digest({"parent": parent, "index": index})
    )


class Execution(Runtime):
    COMPONENT = 45
    SHORT = "execution"
    INITIAL = {"parents": {}, "children": {}, "executions": {}}
    OPTIONS = [
        "parent_id",
        "symbol",
        "side",
        "quantity",
        "limit_price",
        "slices",
        "start_at",
        "interval_ms",
        "quote",
        "risk",
        "child_id",
        "fill",
        "reason",
    ]

    def transition(self, state, c):
        action = c["action"]
        if action == "create":
            obj(
                c,
                [
                    "action",
                    "id",
                    "parent_id",
                    "symbol",
                    "side",
                    "quantity",
                    "limit_price",
                    "slices",
                    "start_at",
                    "interval_ms",
                ],
                ["expected_revision"],
            )
            identity = text(c["parent_id"])
            text(c["symbol"])
            qty = integer(c["quantity"], 1, 1000000)
            slices = integer(c["slices"], 1, min(qty, 500))
            price = num(c["limit_price"], 0)
            if identity in state["parents"] or c["side"] not in {"buy", "sell"} or price <= 0:
                raise ValueError("Unique signed parent required")
            start = stamp(c["start_at"])
            interval = integer(c["interval_ms"], 1, 86400000)
            state["parents"][identity] = {
                "symbol": c["symbol"],
                "side": c["side"],
                "quantity": qty,
                "limit_price": str(price),
                "slices": slices,
                "next": 0,
                "filled": 0,
                "start_at": start,
                "interval_ms": interval,
                "cancelled": False,
            }
            return {
                "parent_id": identity,
                "route": "simulation",
                "first_child_id": child_identity(identity, 0),
            }
        if action == "dispatch":
            obj(c, ["action", "id", "parent_id", "quote", "risk"], ["expected_revision"])
            parent = state["parents"][c["parent_id"]]
            index = parent["next"]
            if parent["cancelled"] or index >= parent["slices"]:
                raise ValueError("No scheduled residual")
            due = moment(parent["start_at"]) + timedelta(milliseconds=index * parent["interval_ms"])
            quote = obj(c["quote"], ["symbol", "bid", "ask", "available_at"])
            bid, ask = num(quote["bid"], 0), num(quote["ask"], 0)
            age = (moment(self.now()) - moment(quote["available_at"])).total_seconds()
            if (
                quote["symbol"] != parent["symbol"]
                or bid <= 0
                or ask < bid
                or not 0 <= age <= 5
                or moment(self.now()) < due
            ):
                raise ValueError("Due schedule and fresh uncrossed quote required")
            child = child_identity(c["parent_id"], index)
            quantity = parent["quantity"] // parent["slices"] + (
                1 if index < parent["quantity"] % parent["slices"] else 0
            )
            risk = obj(
                c["risk"],
                [
                    "approved",
                    "order_id",
                    "symbol",
                    "side",
                    "quantity",
                    "limit_price",
                    "observed_at",
                    "expires_at",
                    "reference",
                ],
            )
            text(risk["reference"])
            if (
                risk["approved"] is not True
                or risk["order_id"] != child
                or risk["symbol"] != parent["symbol"]
                or risk["side"] != parent["side"]
                or integer(risk["quantity"], 1, 1000000) < quantity
                or num(risk["limit_price"]) != Decimal(parent["limit_price"])
                or not 0 <= (moment(self.now()) - moment(risk["observed_at"])).total_seconds() <= 5
                or moment(risk["expires_at"]) <= moment(self.now())
            ):
                raise ValueError("Fresh bound simulation risk approval required")
            record = {
                "id": child,
                "symbol": parent["symbol"],
                "side": parent["side"],
                "quantity": quantity,
                "limit_price": parent["limit_price"],
                "route": "simulation",
                "parent_id": c["parent_id"],
                "reference_mid": str((bid + ask) / 2),
                "filled": 0,
                "status": "prepared",
                "prepared_at": self.now(),
            }
            state["children"][child] = record
            parent["next"] += 1
            return record
        if action == "ack":
            obj(c, ["action", "id", "child_id", "fill"], ["expected_revision"])
            child = state["children"][c["child_id"]]
            fill = obj(c["fill"], ["id", "quantity", "price", "fee", "timestamp"])
            identity = text(fill["id"])
            if identity in state["executions"]:
                if state["executions"][identity] != {"child_id": c["child_id"], "fill": fill}:
                    raise ValueError("Execution conflict")
                return {"duplicate_execution": True}
            quantity = integer(fill["quantity"], 1, child["quantity"] - child["filled"])
            price = num(fill["price"], 0)
            num(fill["fee"], 0)
            if not child["prepared_at"] <= stamp(fill["timestamp"]) <= self.now():
                raise ValueError("Execution timestamp outside prepared interval")
            if (
                price <= 0
                or child["side"] == "buy"
                and price > Decimal(child["limit_price"])
                or child["side"] == "sell"
                and price < Decimal(child["limit_price"])
            ):
                raise ValueError("Execution violates limit")
            child["filled"] += quantity
            child["status"] = "filled" if child["filled"] == child["quantity"] else "partial"
            state["parents"][child["parent_id"]]["filled"] += quantity
            state["executions"][identity] = {"child_id": c["child_id"], "fill": fill}
            return {
                "status": child["status"],
                "filled": child["filled"],
                "signed_slippage": str(
                    (price - Decimal(child["reference_mid"]))
                    * quantity
                    * (1 if child["side"] == "buy" else -1)
                ),
            }
        if action == "cancel":
            obj(c, ["action", "id", "parent_id", "reason"], ["expected_revision"])
            text(c["reason"])
            state["parents"][c["parent_id"]]["cancelled"] = True
            return {
                "cancelled": True,
                "note": "Prepared child intents require explicit broker cancellation; acknowledgements remain admissible",
            }
        raise ValueError("Unsupported execution action")


def analyze(request):
    return Execution().handle(request)
