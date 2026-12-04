"""Durable simulation-only order lifecycle and per-execution reconciliation."""

import os

from .common import integer, obj, precision, text
from .store import Store

INITIAL = {"orders": {}, "executions": {}}


def transition(state, c):
    action = c["action"]
    orders = state["orders"]
    if action == "create":
        o = c["order"]
        obj(o, ["order_id", "symbol", "owner", "side", "quantity_lots", "limit_ticks", "venue"])
        text(o["order_id"])
        text(o["symbol"])
        text(o["owner"])
        integer(o["quantity_lots"], 1, 10**9)
        integer(o["limit_ticks"], 1, 10**9)
        if (
            o["venue"] != "simulation"
            or o["side"] not in {"buy", "sell"}
            or o["order_id"] in orders
            or len(orders) >= 10000
        ):
            raise ValueError("Unique simulation-only order required")
        order = {**o, "state": "created", "filled_lots": 0, "cancel_pending": False}
        orders[o["order_id"]] = order
        return order
    order = orders[c["order_id"]]
    status = order["state"]
    if action == "submit":
        if status != "created":
            raise ValueError("Order cannot be submitted again")
        order["state"] = "pending_new"
    elif action == "ack":
        if status not in {"pending_new", "pending_cancel"}:
            raise ValueError("Unexpected venue acknowledgement")
        order["state"] = "pending_cancel" if order["cancel_pending"] else "working"
    elif action == "request_cancel":
        if status not in {"pending_new", "working", "partial"}:
            raise ValueError("Order cannot request cancel")
        order.update(cancel_pending=True, state="pending_cancel")
    elif action == "cancel_ack":
        if not order["cancel_pending"] or status != "pending_cancel":
            raise ValueError("Unexpected cancel acknowledgement")
        order.update(cancel_pending=False, state="cancelled")
    elif action == "cancel_reject":
        if status != "pending_cancel":
            raise ValueError("Unexpected cancel rejection")
        order.update(cancel_pending=False, state="partial" if order["filled_lots"] else "working")
    elif action == "reject":
        if status not in {"pending_new", "pending_cancel"} or order["filled_lots"]:
            raise ValueError("Unexpected new-order rejection")
        order.update(state="rejected", cancel_pending=False)
    elif action == "fill":
        execution = c["execution"]
        obj(execution, ["execution_id", "quantity_lots", "price_ticks"])
        identity = text(execution["execution_id"])
        quantity = integer(execution["quantity_lots"], 1, 10**9)
        price = integer(execution["price_ticks"], 1, 10**9)
        full = {"order_id": c["order_id"], **execution}
        if identity in state["executions"]:
            if state["executions"][identity] != full:
                raise ValueError("Conflicting execution ID")
            return order
        # A fill may arrive after cancel acknowledgement; accept only within original quantity/limit.
        if (
            status in {"created", "rejected", "filled"}
            or quantity + order["filled_lots"] > order["quantity_lots"]
            or (
                price > order["limit_ticks"]
                if order["side"] == "buy"
                else price < order["limit_ticks"]
            )
        ):
            raise ValueError("Invalid or over-limit execution")
        state["executions"][identity] = full
        order["filled_lots"] += quantity
        if order["filled_lots"] == order["quantity_lots"]:
            order.update(state="filled", cancel_pending=False)
        elif status != "cancelled":
            order["state"] = "pending_cancel" if order["cancel_pending"] else "partial"
    else:
        raise ValueError("Unknown lifecycle action")
    return order


@precision
def analyze(request):
    obj(request, ["action"], ["id", "expected_revision", "order", "order_id", "execution"])
    store = Store(os.environ.get("OMS_ROOT", ".local/oms"), 44, INITIAL)
    if request["action"] == "snapshot":
        return store.snapshot()
    return store.apply(request, transition)
