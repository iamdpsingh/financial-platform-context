"""Causal top-of-book/aggressor replay with explicit queue and latency assumptions."""

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation

from .engine import ACTIONS, BUCKETS, Risk, digest, greedy, integer, load_artifact


def timestamp(value):
    if not isinstance(value, str) or len(value) > 64:
        raise ValueError("Aware timestamp required")
    result = datetime.fromisoformat(value)
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("Aware timestamp required")
    return result.astimezone(UTC)


def validate_dataset(value):
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "source", "split", "events"}
        or value["schema"] != "market-events-v1"
    ):
        raise ValueError("Invalid replay schema")
    source = value["source"]
    if not isinstance(source, dict) or set(source) != {"id", "kind", "rights", "tick_value"}:
        raise ValueError("Replay source declaration required")
    if source["kind"] not in {"synthetic", "observed"}:
        raise ValueError("Explicit data kind required")
    for key in ["id", "rights"]:
        if not isinstance(source[key], str) or not 1 <= len(source[key].strip()) <= 512:
            raise ValueError("Source and permitted-use declaration required")
    try:
        if not isinstance(source["tick_value"], str) or len(source["tick_value"]) > 32:
            raise ValueError("Declared tick value required")
        tick = Decimal(source["tick_value"])
        if not tick.is_finite() or not Decimal("0.00000001") <= tick <= 1000000:
            raise ValueError("Invalid tick value")
    except InvalidOperation as error:
        raise ValueError("Invalid tick value") from error
    rows = value["events"]
    if not isinstance(rows, list) or not 8 <= len(rows) <= 1024:
        raise ValueError("8–1024 events required")
    split = value["split"]
    if not isinstance(split, dict) or set(split) != {"train_end", "validation_end"}:
        raise ValueError("Explicit chronological split required")
    first = integer(split["train_end"], 2, len(rows) - 4, "training boundary")
    integer(split["validation_end"], first + 2, len(rows) - 2, "validation boundary")
    previous_available, previous_event = None, None
    fields = {
        "sequence",
        "event_at",
        "available_at",
        "bid",
        "ask",
        "bid_size",
        "ask_size",
        "aggressor",
        "trade_price",
        "trade_quantity",
    }
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("Invalid event fields")
        integer(row["sequence"], index, index, "contiguous sequence")
        event, available = timestamp(row["event_at"]), timestamp(row["available_at"])
        if (
            available < event
            or previous_available is not None
            and (available <= previous_available or event < previous_event)
        ):
            raise ValueError("Out-of-order or future-unavailable event")
        previous_available, previous_event = available, event
        for key in ["bid", "ask", "trade_price"]:
            integer(row[key], 1, 100000000, key)
        for key in ["bid_size", "ask_size", "trade_quantity"]:
            integer(row[key], 0, 1000000, key)
        if row["bid"] >= row["ask"] or row["aggressor"] not in {"buy", "sell", "none"}:
            raise ValueError("Crossed book or invalid aggressor")
        if (row["aggressor"] == "none") != (row["trade_quantity"] == 0):
            raise ValueError("Trade/aggressor mismatch")
    return rows


def replay_one(config, table, rows, latency, queue_ahead, lifetime, baseline=None, trace=False):
    cash, inventory, previous_mid = config.initial_cash, 0, (rows[0]["bid"] + rows[0]["ask"]) // 2
    active, pending, stopped, events = {}, None, False, []
    fees = fills = rejected = post_only = 0
    penalty = 0.0
    for index, row in enumerate(rows):
        trades = []
        side = (
            "sell" if row["aggressor"] == "buy" else "buy" if row["aggressor"] == "sell" else None
        )
        order = active.get(side)
        crosses = order and (
            (side == "buy" and row["trade_price"] <= order["price"])
            or (side == "sell" and row["trade_price"] >= order["price"])
        )
        if crosses and not stopped:
            consumed = min(order["queue"], row["trade_quantity"])
            order["queue"] -= consumed
            if row["trade_quantity"] > consumed:
                if Risk.permit(config, inventory, cash, side, order["price"], stopped):
                    delta = 1 if side == "buy" else -1
                    cash -= delta * order["price"] + config.fee_ticks
                    inventory += delta
                    fees += config.fee_ticks
                    fills += 1
                    trades.append({"side": side, "price_ticks": order["price"], "quantity": 1})
                else:
                    rejected += 1
                del active[side]
        mid = (row["bid"] + row["ask"]) // 2
        penalty += config.inventory_penalty * inventory**2
        stopped = stopped or cash + inventory * mid - config.initial_cash <= -config.stop_loss_ticks
        if stopped:
            active, pending = {}, None
        # Fills above always precede activation; the activation event cannot fill a new quote.
        if pending is not None and pending["due"] <= index and not stopped:
            active = {}
            for quote_side, offset in zip(["buy", "sell"], ACTIONS[pending["action"]], strict=True):
                if offset is None:
                    continue
                price = pending["mid"] + (-offset if quote_side == "buy" else offset)
                if (
                    price <= 0
                    or quote_side == "buy"
                    and price >= row["ask"]
                    or quote_side == "sell"
                    and price <= row["bid"]
                ):
                    post_only += 1
                    continue
                level = row["bid"] if quote_side == "buy" else row["ask"]
                better = price > level if quote_side == "buy" else price < level
                queue = (
                    0
                    if better
                    else row["bid_size" if quote_side == "buy" else "ask_size"]
                    if price == level
                    else queue_ahead
                )
                active[quote_side] = {"price": price, "queue": queue}
            pending = None
        action = None
        if not stopped and pending is None and (index % lifetime == 0 or not active):
            trend = (mid > previous_mid) - (mid < previous_mid)
            bucket = min(BUCKETS - 1, index * BUCKETS // len(rows))
            state = ((inventory + config.inventory_limit) * 3 + trend + 1) * BUCKETS + bucket
            if baseline == "inventory_skew":
                action = 3 if inventory > 0 else 2 if inventory < 0 else 1
            elif baseline == "symmetric":
                action = 1
            else:
                action = greedy(table[state])
            pending = {"action": action, "mid": mid, "due": index + latency + 1}
        previous_mid = mid
        if trace:
            events.append(
                {
                    "sequence": row["sequence"],
                    "decision_at": row["available_at"],
                    "mid": mid,
                    "action": action,
                    "fills": trades,
                    "cash_ticks": cash,
                    "inventory": inventory,
                    "equity_ticks": cash + inventory * mid,
                    "risk_stopped": stopped,
                }
            )
    final = rows[-1]
    liquidation_price = final["bid"] if inventory >= 0 else final["ask"]
    liquidation_cost = abs(inventory) * (config.liquidation_cost_ticks + config.fee_ticks)
    cash_before, inventory_before = cash, inventory
    cash += inventory * liquidation_price - liquidation_cost
    fees += liquidation_cost
    pnl = cash - config.initial_cash
    result = {
        "pnl_ticks": pnl,
        "objective": pnl - penalty,
        "cost_ticks": fees,
        "fills": fills,
        "inventory": 0,
        "risk_rejections": rejected,
        "post_only_rejections": post_only,
        "risk_stopped": stopped,
        "settlement": {
            "cash_before": cash_before,
            "inventory_before": inventory_before,
            "price_ticks": liquidation_price,
            "cost_ticks": liquidation_cost,
            "cash_after": cash,
            "inventory_after": 0,
        },
    }
    if trace:
        result["trace"] = events
    return result


def replay(
    artifact,
    dataset,
    partition="test",
    latency_events=1,
    queue_ahead=10,
    quote_lifetime_events=5,
    trace=False,
):
    config, table = load_artifact(artifact)
    rows = validate_dataset(dataset)
    integer(latency_events, 0, 50, "latency")
    integer(queue_ahead, 0, 1000000, "queue estimate")
    integer(quote_lifetime_events, 1, 100, "quote lifetime")
    if type(trace) is not bool or partition not in {"train", "validation", "test"}:
        raise ValueError("Invalid replay options")
    first, second = dataset["split"]["train_end"], dataset["split"]["validation_end"]
    start, end = {"train": (0, first), "validation": (first, second), "test": (second, len(rows))}[
        partition
    ]
    used = rows[start:end]
    policies = {
        name: replay_one(
            config,
            table,
            used,
            latency_events,
            queue_ahead,
            quote_lifetime_events,
            baseline,
            trace and name == "learned",
        )
        for name, baseline in [
            ("learned", None),
            ("inventory_skew", "inventory_skew"),
            ("symmetric", "symmetric"),
        ]
    }
    return {
        "artifact_sha256": artifact["sha256"],
        "dataset_sha256": digest(dataset),
        "source": dataset["source"],
        "partition": partition,
        "start_sequence": start,
        "end_sequence_exclusive": end,
        "policies": policies,
        "training_disabled": True,
        "assumptions": {
            "latency_events": latency_events,
            "queue_ahead": queue_ahead,
            "quote_lifetime_events": quote_lifetime_events,
            "activation_event_cannot_fill": True,
            "historical_market_impact": "not modelled",
        },
        "limitations": "Supplied provenance/rights are assertions. Top-of-book queues are declared approximations; no real-data calibration or market superiority follows.",
    }
