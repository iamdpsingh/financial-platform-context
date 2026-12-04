"""Atomic simulation reservations, latched circuit state and actual-clock quote freshness."""

import os
from datetime import UTC, datetime
from decimal import Decimal

from .common import integer, num, obj, precision, rows, stamp, text
from .store import Store

INITIAL = {
    "rules": None,
    "kill": False,
    "kill_reason": None,
    "connected": False,
    "risk": None,
    "reservations": {},
}


class Enforcement:
    def __init__(self, root, clock=None):
        self.store = Store(root, 59, INITIAL)
        self.clock = clock or (lambda: datetime.now(UTC))

    def fresh(self, time, age):
        now = stamp(self.clock().isoformat())
        time = stamp(time)
        seconds = (
            datetime.fromisoformat(now.replace("Z", "+00:00"))
            - datetime.fromisoformat(time.replace("Z", "+00:00"))
        ).total_seconds()
        return 0 <= seconds <= age

    def safe(self, state):
        rules = state["rules"]
        risk = state["risk"]
        return (
            rules is not None
            and state["connected"]
            and risk is not None
            and self.fresh(risk["timestamp"], rules["max_age_seconds"])
            and num(risk["equity"]) > 0
            and 1 - num(risk["equity"]) / num(risk["peak_equity"]) < num(rules["max_drawdown"])
        )

    def transition(self, state, c):
        action = c["action"]
        if action == "configure":
            rule = c["rules"]
            obj(
                rule,
                [
                    "version",
                    "max_order_notional",
                    "max_gross_notional",
                    "max_symbol_units",
                    "max_open_orders",
                    "max_drawdown",
                    "max_age_seconds",
                    "route",
                ],
            )
            text(rule["version"])
            for k in ["max_order_notional", "max_gross_notional", "max_symbol_units"]:
                if num(rule[k], minimum=0) <= 0:
                    raise ValueError("Positive risk limits required")
            integer(rule["max_open_orders"], 1, 10000)
            integer(rule["max_age_seconds"], 1, 3600)
            if not 0 < num(rule["max_drawdown"]) <= 1 or rule["route"] != "simulation":
                raise ValueError("Simulation-only rule with valid drawdown required")
            if state["rules"] is not None and state["rules"] != rule:
                raise ValueError("Immutable rule version/root")
            state["rules"] = rule
            return {"configured": True}
        if action == "health":
            if type(c["connected"]) is not bool:
                raise ValueError("Explicit health boolean required")
            state["connected"] = c["connected"]
            if not c["connected"]:
                state.update(kill=True, kill_reason="disconnected")
            return {"connected": state["connected"], "kill": state["kill"]}
        if action == "risk_update":
            r = c["risk"]
            obj(r, ["equity", "peak_equity", "positions", "timestamp"])
            equity = num(r["equity"])
            peak = num(r["peak_equity"], minimum=0)
            stamp(r["timestamp"])
            seen = set()
            if peak <= 0 or equity > peak:
                raise ValueError("Positive peak at least equity required")
            for p in rows(r["positions"], maximum=1000, empty=True):
                obj(p, ["symbol", "quantity", "mark"])
                symbol = text(p["symbol"])
                num(p["quantity"])
                if symbol in seen or num(p["mark"], minimum=0) <= 0:
                    raise ValueError("Unique marked position required")
                seen.add(symbol)
            state["risk"] = r
            if state["rules"] is not None and 1 - equity / peak >= num(
                state["rules"]["max_drawdown"]
            ):
                state.update(kill=True, kill_reason="drawdown")
            return {"updated": True, "kill": state["kill"]}
        if action == "kill":
            state.update(kill=True, kill_reason=text(c["reason"]))
            return {"kill": True}
        if action == "reset":
            if (
                c.get("expected_revision") is None
                or not self.safe(state)
                or any(r["status"] == "open" for r in state["reservations"].values())
            ):
                raise ValueError("Reset requires CAS, fresh healthy risk and no open reservations")
            state.update(kill=False, kill_reason=None)
            return {"kill": False}
        if action == "settle":
            reservation = state["reservations"][c["order_id"]]
            remaining = num(c["remaining_quantity"], minimum=0)
            old_quantity = Decimal(reservation["quantity"])
            if (
                reservation["status"] != "open"
                or remaining >= old_quantity
                or not self.fresh(c["risk"]["timestamp"], state["rules"]["max_age_seconds"])
            ):
                raise ValueError("Open reservation, positive fill and fresh risk report required")
            old_held = sum(
                (
                    num(p["quantity"])
                    for p in state["risk"]["positions"]
                    if p["symbol"] == reservation["symbol"]
                ),
                num("0"),
            )
            new_held = sum(
                (
                    num(p["quantity"])
                    for p in c["risk"]["positions"]
                    if p["symbol"] == reservation["symbol"]
                ),
                num("0"),
            )
            signed_fill = (old_quantity - remaining) * (1 if reservation["side"] == "buy" else -1)
            if new_held != old_held + signed_fill:
                raise ValueError("Settlement position change must match filled reserved quantity")
            updated = self.transition(state, {"action": "risk_update", "risk": c["risk"]})
            reservation.update(
                quantity=str(remaining),
                notional=str(remaining * Decimal(reservation["price"])),
                status="open" if remaining else "settled",
            )
            return {
                "settled": c["order_id"],
                "remaining_quantity": str(remaining),
                "kill": updated["kill"],
            }
        if action == "release":
            reservation = state["reservations"][c["order_id"]]
            if reservation["status"] != "open":
                raise ValueError("Reservation already closed")
            reservation["status"] = "released"
            return {"released": c["order_id"]}
        if action != "reserve" or state["rules"] is None:
            raise ValueError("Configure risk before reserving")
        o = c["order"]
        obj(o, ["order_id", "symbol", "side", "quantity", "quote", "route"])
        identity = text(o["order_id"])
        symbol = text(o["symbol"])
        quantity = num(o["quantity"], minimum=0)
        quote = o["quote"]
        obj(quote, ["price", "timestamp", "available_at"])
        price = num(quote["price"], minimum=0)
        timestamp = stamp(quote["timestamp"])
        available = stamp(quote["available_at"])
        rules = state["rules"]
        reasons = []
        if (
            identity in state["reservations"]
            or quantity <= 0
            or price <= 0
            or o["side"] not in {"buy", "sell"}
            or available < timestamp
        ):
            raise ValueError("Unique valid signed reservation required")
        if o["route"] != "simulation":
            reasons.append("route_denied")
        if state["kill"]:
            reasons.append("kill_latched")
        if not self.safe(state):
            reasons.append("risk_unavailable_or_unhealthy")
        if not self.fresh(timestamp, rules["max_age_seconds"]) or not self.fresh(
            available, rules["max_age_seconds"]
        ):
            reasons.append("stale_or_future_quote")
        open_res = [r for r in state["reservations"].values() if r["status"] == "open"]
        notional = quantity * price
        if notional > num(rules["max_order_notional"]):
            reasons.append("order_notional")
        current = state["risk"]["positions"] if state["risk"] is not None else []
        gross = (
            sum((abs(num(p["quantity"])) * num(p["mark"]) for p in current), num("0"))
            + sum((Decimal(r["notional"]) for r in open_res), num("0"))
            + notional
        )
        if gross > num(rules["max_gross_notional"]):
            reasons.append("gross_notional")
        # Worst same-direction quantity: opposing reservations do not create false netting headroom.
        held = sum((num(p["quantity"]) for p in current if p["symbol"] == symbol), num("0"))
        buys = sum(
            (num(r["quantity"]) for r in open_res if r["symbol"] == symbol and r["side"] == "buy"),
            num("0"),
        )
        sells = sum(
            (num(r["quantity"]) for r in open_res if r["symbol"] == symbol and r["side"] == "sell"),
            num("0"),
        )
        buys += quantity if o["side"] == "buy" else 0
        sells += quantity if o["side"] == "sell" else 0
        if max(abs(held + buys), abs(held - sells)) > num(rules["max_symbol_units"]):
            reasons.append("symbol_units")
        if len(open_res) >= rules["max_open_orders"]:
            reasons.append("open_order_count")
        if not reasons:
            state["reservations"][identity] = {
                "status": "open",
                "symbol": symbol,
                "side": o["side"],
                "quantity": str(quantity),
                "notional": str(notional),
                "price": str(price),
                "rule_version": rules["version"],
            }
        return {
            "approved": not reasons,
            "reasons": reasons,
            "order_id": identity,
            "rule_version": rules["version"],
        }


@precision
def analyze(request):
    obj(
        request,
        ["action"],
        [
            "id",
            "expected_revision",
            "rules",
            "connected",
            "risk",
            "reason",
            "order_id",
            "remaining_quantity",
            "order",
        ],
    )
    system = Enforcement(os.environ.get("ENFORCEMENT_ROOT", ".local/enforcement"))
    if request["action"] == "snapshot":
        return system.store.snapshot()
    return system.store.apply(request, system.transition)
