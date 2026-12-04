"""Independent causal order oracle and fill/cash audit; does not call the builder."""

from decimal import Decimal

from .common import integer, num, obj, precision, rows, stamp, text
from .protocol import artifact, observations


@precision
def analyze(r):
    obj(
        r,
        [
            "artifact",
            "orders",
            "fills",
            "initial_cash",
            "final_cash",
            "initial_position",
            "final_position",
            "require_complete",
        ],
    )
    sha = artifact(r["artifact"])
    spec = r["artifact"]["spec"]
    if type(r["require_complete"]) is not bool:
        raise ValueError("Boolean completeness required")
    cash = num(r["initial_cash"], 0)
    initial = integer(r["initial_position"], 0, spec["max_units"])
    orders = {}
    findings = []
    previous = None
    for order in rows(r["orders"], 1000, empty=True):
        obj(
            order,
            [
                "id",
                "symbol",
                "side",
                "quantity",
                "limit_price",
                "decision_at",
                "submitted_at",
                "route",
                "position_before",
                "history",
            ],
        )
        identity = text(order["id"])
        if identity in orders:
            raise ValueError("Duplicate order identity")
        decision_at = stamp(order["decision_at"])
        submitted = stamp(order["submitted_at"])
        quantity = integer(order["quantity"], 1, 1000000)
        price = num(order["limit_price"], 0)
        before = integer(order["position_before"], 0, spec["max_units"])
        if price <= 0 or order["side"] not in {"buy", "sell"}:
            raise ValueError("Valid signed limit order required")
        if order["route"] != "simulation" or order["symbol"] != spec["symbol"]:
            findings.append(f"unauthorized_order:{identity}")
        if submitted <= decision_at or previous is not None and decision_at <= previous:
            findings.append(f"causal_order_time:{identity}")
        previous = decision_at
        prices = observations(order["history"], spec["symbol"], decision_at)
        if len(prices) <= spec["window"]:
            expected = 0
        else:
            # Independent oracle: compare last price to an explicit earlier-window band.
            mean = sum(prices[-spec["window"] - 1 : -1], Decimal(0)) / spec["window"]
            active = (
                prices[-1] > mean * (1 + num(spec["threshold"]))
                if spec["mode"] == "trend"
                else prices[-1] < mean * (1 - num(spec["threshold"]))
            )
            raw = (spec["max_units"] if active else 0) - before
            expected = min(abs(raw), spec["max_order_units"]) * (1 if raw > 0 else -1)
        signed = quantity if order["side"] == "buy" else -quantity
        if signed != expected:
            findings.append(f"strategy_intent_mismatch:{identity}")
        orders[identity] = {
            "raw": order,
            "quantity": quantity,
            "price": price,
            "filled": 0,
            "decision_at": decision_at,
            "submitted": submitted,
            "before": before,
        }
    position = initial
    ids = set()
    previous_fill = None
    normalized_fills = []
    for fill in rows(r["fills"], 10000, empty=True):
        obj(fill, ["id", "order_id", "timestamp", "quantity", "price", "fee"])
        identity = text(fill["id"])
        timestamp = stamp(fill["timestamp"])
        if identity in ids:
            findings.append(f"duplicate_execution:{identity}")
            continue
        ids.add(identity)
        if fill["order_id"] not in orders:
            findings.append(f"unmatched_execution:{identity}")
            continue
        order = orders[fill["order_id"]]
        quantity = integer(fill["quantity"], 1, 1000000)
        price = num(fill["price"], 0)
        fee = num(fill["fee"], 0)
        if price <= 0:
            raise ValueError("Positive fill price required")
        if (
            timestamp < order["submitted"]
            or previous_fill is not None
            and timestamp < previous_fill
        ):
            findings.append(f"execution_time_gap:{identity}")
        previous_fill = timestamp
        order["filled"] += quantity
        signed = quantity if order["raw"]["side"] == "buy" else -quantity
        if order["filled"] > order["quantity"]:
            findings.append(f"overfill:{identity}")
        if (
            order["raw"]["side"] == "buy"
            and price > order["price"]
            or order["raw"]["side"] == "sell"
            and price < order["price"]
        ):
            findings.append(f"limit_violation:{identity}")
        if fee != quantity * price * num(spec["cost_bps"]) / 10000:
            findings.append(f"fee_mismatch:{identity}")
        cash -= signed * price + fee
        position += signed
        if cash < 0 or not 0 <= position <= spec["max_units"]:
            findings.append(f"capital_or_inventory_violation:{identity}")
        normalized_fills.append((timestamp, signed))
    for identity, order in orders.items():
        known_position = initial + sum(
            q for ts, q in normalized_fills if ts <= order["decision_at"]
        )
        if known_position != order["before"]:
            findings.append(f"position_provenance:{identity}")
        if r["require_complete"] and order["filled"] != order["quantity"]:
            findings.append(f"incomplete_execution:{identity}")
    if cash != num(r["final_cash"]) or position != integer(r["final_position"], 0, 1000000):
        findings.append("ledger_mismatch")
    return {
        "strategy_sha256": sha,
        "passed": not findings,
        "findings": sorted(set(findings)),
        "expected_cash": str(cash),
        "expected_position": position,
        "interpretation": "Independent safe-rule and supplied execution/ledger consistency audit; not code sandboxing or real execution attestation",
    }
