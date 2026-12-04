"""Bounded retained snapshot/delta feed and explicit cursor resynchronization."""

import os

from .common import integer, obj, precision, rows, text
from .store import Store

INITIAL = {"epoch": None, "sequence": 0, "levels": {"bids": {}, "asks": {}}, "events": []}


def changes(levels, updates):
    seen = set()
    for item in rows(updates, maximum=1000, empty=True):
        obj(item, ["side", "price_ticks", "quantity_lots"])
        side = item["side"]
        price = integer(item["price_ticks"], 1, 10**9)
        quantity = integer(item["quantity_lots"], 0, 10**15)
        key = (side, price)
        if side not in {"bids", "asks"} or key in seen:
            raise ValueError("Unique valid level updates required")
        seen.add(key)
        if quantity:
            levels[side][str(price)] = quantity
        else:
            levels[side].pop(str(price), None)


def snapshot(state):
    return {
        "epoch": state["epoch"],
        "sequence": state["sequence"],
        "levels": {
            side: [
                {"price_ticks": int(p), "quantity_lots": q}
                for p, q in sorted(
                    values.items(), key=lambda kv: int(kv[0]), reverse=side == "bids"
                )
            ]
            for side, values in state["levels"].items()
        },
    }


def transition(state, c):
    if c["action"] == "reset":
        epoch = text(c["epoch"])
        sequence = integer(c["sequence"], 0, 10**15)
        if epoch == state["epoch"]:
            raise ValueError("Reset must start a new epoch")
        state.update(epoch=epoch, sequence=sequence, levels={"bids": {}, "asks": {}}, events=[])
        changes(state["levels"], c["changes"])
        return snapshot(state)
    if c["action"] != "publish" or state["epoch"] is None:
        raise ValueError("Initialize a feed epoch first")
    if c["epoch"] != state["epoch"] or integer(c["sequence"], 1, 10**15) != state["sequence"] + 1:
        raise ValueError("Feed sequence gap or wrong epoch")
    changes(state["levels"], c["changes"])
    state["sequence"] = c["sequence"]
    event = {"epoch": c["epoch"], "sequence": c["sequence"], "changes": c["changes"]}
    state["events"].append(event)
    state["events"] = state["events"][-1000:]
    return event


@precision
def analyze(request):
    obj(
        request,
        ["action"],
        ["id", "expected_revision", "epoch", "sequence", "changes", "after_sequence", "limit"],
    )
    store = Store(os.environ.get("FEED_ROOT", ".local/feed"), 43, INITIAL)
    if request["action"] in {"snapshot", "poll"}:
        state = store.snapshot()["state"]
        snap = snapshot(state)
        if request["action"] == "snapshot":
            return snap
        cursor = integer(request["after_sequence"], 0, 10**15)
        limit = integer(request.get("limit", 100), 1, 1000)
        if cursor > state["sequence"] and request["epoch"] == state["epoch"]:
            raise ValueError("Cursor ahead of feed")
        oldest = state["events"][0]["sequence"] - 1 if state["events"] else state["sequence"]
        if request["epoch"] != state["epoch"] or cursor < oldest:
            return {"resync_required": True, "snapshot": snap, "events": []}
        events = [e for e in state["events"] if e["sequence"] > cursor][:limit]
        return {
            "resync_required": False,
            "events": events,
            "next_sequence": events[-1]["sequence"] if events else cursor,
            "caught_up": not events or events[-1]["sequence"] == state["sequence"],
        }
    return store.apply(request, transition)
