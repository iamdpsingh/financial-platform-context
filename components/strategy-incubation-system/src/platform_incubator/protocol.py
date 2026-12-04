"""Safe declarative long/flat moving-average strategy contract v1."""

from decimal import Decimal

from .common import digest, integer, num, obj, precision, rows, stamp, text


@precision
def specification(value):
    obj(
        value,
        [
            "schema",
            "name",
            "symbol",
            "mode",
            "window",
            "threshold",
            "max_units",
            "max_order_units",
            "cost_bps",
            "timing",
            "route",
        ],
    )
    if (
        value["schema"] != "strategy-v1"
        or value["mode"] not in {"trend", "reversion"}
        or value["timing"] != "close_to_next_event"
        or value["route"] != "simulation"
    ):
        raise ValueError("Unsupported strategy contract; simulation only")
    text(value["name"])
    text(value["symbol"])
    integer(value["window"], 1, 500)
    integer(value["max_units"], 1, 1000000)
    integer(value["max_order_units"], 1, value["max_units"])
    num(value["threshold"], 0, 1)
    num(value["cost_bps"], 0, 1000)
    return digest(value)


@precision
def artifact(value):
    obj(value, ["schema", "spec", "spec_sha256"])
    if (
        value["schema"] != "safe-strategy-v1"
        or specification(value["spec"]) != value["spec_sha256"]
    ):
        raise ValueError("Invalid strategy artifact")
    return digest(value)


@precision
def observations(value, symbol, known_at):
    known = stamp(known_at)
    output = []
    previous = None
    for row in rows(value, 10000):
        obj(row, ["timestamp", "available_at", "symbol", "close"])
        ts = stamp(row["timestamp"])
        available = stamp(row["available_at"])
        close = num(row["close"], 0)
        if (
            row["symbol"] != symbol
            or close <= 0
            or available < ts
            or available >= known
            or ts >= known
            or previous is not None
            and ts <= previous
        ):
            raise ValueError(
                "Ordered, positive, strictly previously available observations required"
            )
        output.append(close)
        previous = ts
    return output


@precision
def decision(spec, history, decision_at, position):
    specification(spec)
    position = integer(position, 0, spec["max_units"])
    values = observations(history, spec["symbol"], decision_at)
    if len(values) <= spec["window"]:
        return {"status": "warmup", "target_units": position, "order": None}
    average = sum(values[-spec["window"] - 1 : -1], Decimal(0)) / spec["window"]
    deviation = values[-1] / average - 1
    threshold = num(spec["threshold"])
    active = deviation > threshold if spec["mode"] == "trend" else deviation < -threshold
    target = spec["max_units"] if active else 0
    delta = max(-spec["max_order_units"], min(spec["max_order_units"], target - position))
    order = (
        None
        if delta == 0
        else {
            "symbol": spec["symbol"],
            "side": "buy" if delta > 0 else "sell",
            "quantity": abs(delta),
            "route": "simulation",
            "decision_at": stamp(decision_at),
        }
    )
    return {
        "status": "ready",
        "reference_mean": str(average),
        "deviation": str(deviation),
        "target_units": target,
        "order": order,
    }
