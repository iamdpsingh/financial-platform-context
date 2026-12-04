"""Research-to-paper gates with immutable bound evidence and explicit rollback."""

from datetime import datetime

from .common import digest, num, obj, stamp, text
from .protocol import artifact
from .runtime import Runtime


class Incubator(Runtime):
    COMPONENT = 65
    SHORT = "incubator"
    INITIAL = {"candidates": {}}
    OPTIONS = ["candidate_id", "artifact", "evidence", "stage", "reason", "max_paper_notional"]

    def transition(self, state, c):
        action = c["action"]
        identity = text(c["candidate_id"])
        if action == "register":
            obj(
                c,
                ["action", "id", "candidate_id", "artifact", "max_paper_notional"],
                ["expected_revision"],
            )
            sha = artifact(c["artifact"])
            limit = num(c["max_paper_notional"], 0)
            if identity in state["candidates"] or limit <= 0:
                raise ValueError("Unique bounded candidate required")
            state["candidates"][identity] = {
                "strategy_sha256": sha,
                "stage": "research",
                "max_paper_notional": str(limit),
                "evidence": {},
                "history": [{"stage": "research", "at": self.now()}],
            }
            return state["candidates"][identity]
        record = state["candidates"][identity]
        if action == "evidence":
            obj(c, ["action", "id", "candidate_id", "evidence"], ["expected_revision"])
            e = obj(
                c["evidence"], ["kind", "strategy_sha256", "passed", "observed_at", "reference"]
            )
            if (
                e["kind"] not in {"verification", "validation", "risk"}
                or type(e["passed"]) is not bool
                or e["strategy_sha256"] != record["strategy_sha256"]
            ):
                raise ValueError("Bound evidence required")
            text(e["reference"])
            stamp(e["observed_at"])
            if any(
                old["kind"] == e["kind"]
                and stamp(old["observed_at"]) == stamp(e["observed_at"])
                and old != e
                for old in record["evidence"].values()
            ):
                raise ValueError("Same-time evidence conflict")
            record["evidence"][digest(e)] = e
            return {"evidence_sha256": digest(e)}
        if action == "rollback":
            obj(c, ["action", "id", "candidate_id", "reason"], ["expected_revision"])
            text(c["reason"])
            record["stage"] = "research"
            record["evidence"] = {}
            record["history"].append({"stage": "research", "reason": c["reason"], "at": self.now()})
        elif action == "promote":
            obj(c, ["action", "id", "candidate_id", "stage"], ["expected_revision"])
            target = c["stage"]
            stages = {
                "research": ("verified", ["verification"]),
                "verified": ("validated", ["verification", "validation"]),
                "validated": ("paper", ["verification", "validation", "risk"]),
            }
            if record["stage"] not in stages or target != stages[record["stage"]][0]:
                raise ValueError("Sequential paper-only lifecycle required")
            for kind in stages[record["stage"]][1]:
                matches = [e for e in record["evidence"].values() if e["kind"] == kind]
                if not matches:
                    raise ValueError("Missing evidence")
                latest = max(matches, key=lambda e: stamp(e["observed_at"]))
                age = (
                    datetime.fromisoformat(self.now().replace("Z", "+00:00"))
                    - datetime.fromisoformat(stamp(latest["observed_at"]).replace("Z", "+00:00"))
                ).total_seconds()
                if not latest["passed"] or not 0 <= age <= 3600:
                    raise ValueError("Latest fresh passing evidence required")
            record["stage"] = target
            record["history"].append({"stage": target, "at": self.now()})
        else:
            raise ValueError("Unsupported incubation action")
        return {
            "candidate_id": identity,
            "stage": record["stage"],
            "route": "simulation",
            "max_paper_notional": record["max_paper_notional"],
        }


def analyze(request):
    return Incubator().handle(request)
