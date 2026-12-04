"""Explicit level-book and signed execution diagnostics; no inferred hidden liquidity."""

from .common import integer, num, obj, precision, rows


@precision
def analyze(request):
    obj(request, ["bids", "asks", "tick_size", "lot_size", "depth_levels", "executions"])
    tick = num(request["tick_size"], minimum=0)
    lot = num(request["lot_size"], minimum=0)
    depth = integer(request["depth_levels"], 1, 100)
    if min(tick, lot) <= 0:
        raise ValueError("Positive book units required")
    sides = {}
    for name, reverse in [("bids", True), ("asks", False)]:
        data = rows(request[name], maximum=1000, empty=True)
        seen = set()
        levels = []
        for level in data:
            obj(level, ["price_ticks", "quantity_lots"])
            p = integer(level["price_ticks"], 1, 10**9)
            q = integer(level["quantity_lots"], 1, 10**15)
            if p in seen:
                raise ValueError("Duplicate price level")
            seen.add(p)
            levels.append((p, q))
        if levels != sorted(levels, reverse=reverse):
            raise ValueError("Explicit sorted level snapshot required")
        sides[name] = levels
    bids, asks = sides["bids"], sides["asks"]
    bid = None if not bids else num(bids[0][0]) * tick
    ask = None if not asks else num(asks[0][0]) * tick
    spread = None if bid is None or ask is None else ask - bid
    mid = None if spread is None else (ask + bid) / 2
    bid_depth = sum((num(q) * lot for p, q in bids[:depth]), num("0"))
    ask_depth = sum((num(q) * lot for p, q in asks[:depth]), num("0"))
    total = bid_depth + ask_depth
    metrics = []
    seen = set()
    for trade in rows(request["executions"], maximum=1000, empty=True):
        obj(trade, ["id", "side", "price", "quantity", "arrival_mid"])
        identity = trade["id"]
        p = num(trade["price"], minimum=0)
        q = num(trade["quantity"], minimum=0)
        arrival = num(trade["arrival_mid"], minimum=0)
        if identity in seen or trade["side"] not in {"buy", "sell"} or min(p, q, arrival) <= 0:
            raise ValueError("Unique signed execution with positive reference required")
        seen.add(identity)
        signed = (p - arrival) * (1 if trade["side"] == "buy" else -1)
        metrics.append(
            {
                "id": identity,
                "signed_slippage": str(signed),
                "effective_spread": str(2 * signed),
                "cost_vs_arrival": str(signed * q),
            }
        )
    return {
        "book_state": "one_sided"
        if spread is None
        else "crossed"
        if spread < 0
        else "locked"
        if spread == 0
        else "normal",
        "spread": None if spread is None else str(spread),
        "mid": None if mid is None else str(mid),
        "relative_spread": None if mid is None else str(spread / mid),
        "bid_depth": str(bid_depth),
        "ask_depth": str(ask_depth),
        "imbalance": None if total == 0 else str((bid_depth - ask_depth) / total),
        "executions": metrics,
    }
