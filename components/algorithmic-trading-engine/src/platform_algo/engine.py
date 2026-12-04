"""Durable safe-strategy scheduler and simulation-only order outbox."""

from datetime import datetime

from .common import digest, integer, num, obj, stamp, text
from .protocol import artifact, decision
from .runtime import Runtime


def moment(v):
    return datetime.fromisoformat(stamp(v).replace("Z", "+00:00"))


class Algo(Runtime):
    COMPONENT = 46
    SHORT = "algo"
    INITIAL = {
        "artifact": None,
        "position": 0,
        "pending": None,
        "kill": False,
        "last_bar": None,
        "intents": {},
        "executions": {},
        "bars": {},
    }
    OPTIONS = [
        "artifact",
        "validation",
        "bar_id",
        "history",
        "decision_at",
        "quote",
        "risk",
        "intent_id",
        "fill",
        "reason",
    ]

    def transition(self, state, c):
        action = c["action"]
        if action == "configure":
            obj(c, ["action", "id", "artifact", "validation"], ["expected_revision"])
            sha = artifact(c["artifact"])
            e = obj(c["validation"], ["strategy_sha256", "passed", "observed_at", "reference"])
            text(e["reference"])
            if (
                state["artifact"] is not None
                or e["passed"] is not True
                or e["strategy_sha256"] != sha
                or not 0 <= (moment(self.now()) - moment(e["observed_at"])).total_seconds() <= 86400
            ):
                raise ValueError("Immutable artifact and fresh passing validation required")
            state["artifact"] = c["artifact"]
            return {"strategy_sha256": sha, "route": "simulation"}
        if state["artifact"] is None:
            raise ValueError("Validated configuration required")
        if action == "kill":
            obj(c, ["action", "id", "reason"], ["expected_revision"])
            text(c["reason"])
            state["kill"] = True
            return {
                "kill": True,
                "pending": state["pending"],
                "note": "Pending broker intent needs explicit cancellation or settlement; kill blocks new intents",
            }
        if action == "ack":
            obj(c, ["action", "id", "intent_id", "fill"], ["expected_revision"])
            intent = state["intents"][c["intent_id"]]
            fill = obj(c["fill"], ["id", "quantity", "timestamp"])
            identity = text(fill["id"])
            if identity in state["executions"]:
                if state["executions"][identity] != {"intent_id": c["intent_id"], "fill": fill}:
                    raise ValueError("Conflicting execution")
                return {"duplicate_execution": True}
            qty = integer(fill["quantity"], 1, intent["quantity"] - intent["filled"])
            if not intent["created_at"] <= stamp(fill["timestamp"]) <= self.now():
                raise ValueError("Execution timestamp outside intent interval")
            state["position"] += qty * (1 if intent["side"] == "buy" else -1)
            if not 0 <= state["position"] <= state["artifact"]["spec"]["max_units"]:
                raise ValueError("Position invariant")
            intent["filled"] += qty
            if intent["filled"] == intent["quantity"]:
                state["pending"] = None
            state["executions"][identity] = {"intent_id": c["intent_id"], "fill": fill}
            return {"position": state["position"], "pending": state["pending"]}
        obj(
            c,
            ["action", "id", "bar_id", "history", "decision_at", "quote", "risk"],
            ["expected_revision"],
        )
        if action != "event":
            raise ValueError("Unsupported algo action")
        bar = text(c["bar_id"])
        body = digest({k: v for k, v in c.items() if k not in {"id", "expected_revision"}})
        if bar in state["bars"]:
            if state["bars"][bar]["digest"] != body:
                raise ValueError("Immutable event conflict")
            return state["bars"][bar]["result"]
        at = stamp(c["decision_at"])
        if (
            state["kill"]
            or state["pending"] is not None
            or not 0 <= (moment(self.now()) - moment(at)).total_seconds() <= 5
            or state["last_bar"] is not None
            and at <= state["last_bar"]
        ):
            raise ValueError("Healthy fresh ordered event with settled prior intent required")
        result = decision(state["artifact"]["spec"], c["history"], at, state["position"])
        if result["order"]:
            q = obj(c["quote"], ["symbol", "price", "available_at"])
            price = num(q["price"], 0)
            if (
                q["symbol"] != result["order"]["symbol"]
                or price <= 0
                or not 0 <= (moment(self.now()) - moment(q["available_at"])).total_seconds() <= 5
            ):
                raise ValueError("Fresh compatible quote required")
            identity = digest({"strategy": artifact(state["artifact"]), "bar": bar})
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
                or risk["order_id"] != identity
                or risk["symbol"] != q["symbol"]
                or risk["side"] != result["order"]["side"]
                or integer(risk["quantity"], 1, 1000000) < result["order"]["quantity"]
                or num(risk["limit_price"]) != price
                or not 0 <= (moment(self.now()) - moment(risk["observed_at"])).total_seconds() <= 5
                or moment(risk["expires_at"]) <= moment(self.now())
            ):
                raise ValueError("Fresh bound risk approval required")
            intent = {
                **result["order"],
                "id": identity,
                "limit_price": str(price),
                "filled": 0,
                "created_at": self.now(),
            }
            state["intents"][identity] = intent
            state["pending"] = identity
            result["intent"] = intent
        else:
            result["intent"] = None
        state["last_bar"] = at
        state["bars"][bar] = {"digest": body, "result": result}
        return result


def analyze(request):
    return Algo().handle(request)
