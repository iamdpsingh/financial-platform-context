"""Immutable strategy versions with host-authorized, evidence-gated lifecycle."""

from datetime import datetime

from .common import digest, integer, obj, stamp, text
from .protocol import artifact
from .runtime import Runtime


class Registry(Runtime):
    COMPONENT = 39
    SHORT = "registry"
    INITIAL = {"roles": {"owner": "owner"}, "versions": {}, "active": None}
    OPTIONS = ["principal", "role", "name", "version", "artifact", "evidence", "stage", "reason"]

    def handle(self, request):
        response = super().handle(request)
        if request["action"] == "snapshot":
            active = response["state"]["active"]
            eligible = False
            if active is not None:
                try:
                    self.require_evidence(
                        response["state"]["versions"][active],
                        ["verification", "validation", "paper"],
                    )
                    eligible = True
                except ValueError:
                    pass  # Historical activation is retained; effective eligibility expires.
            response["effective_active"] = active if eligible else None
        return response

    def authorize(self, r):
        self.permit(self.store.snapshot()["state"], r["action"])

    def permit(self, state, action):
        role = state["roles"].get(self.principal)
        allowed = {
            "owner": {"snapshot", "grant", "register", "evidence", "promote", "activate", "retire"},
            "researcher": {"snapshot", "register"},
            "reviewer": {"snapshot", "evidence", "promote"},
            "viewer": {"snapshot"},
        }
        if role not in allowed or action not in allowed[role]:
            raise ValueError("Unauthorized registry operation")

    def require_evidence(self, record, kinds):
        at = datetime.fromisoformat(self.now().replace("Z", "+00:00"))
        for kind in kinds:
            matches = [e for e in record["evidence"].values() if e["kind"] == kind]
            if not matches:
                raise ValueError("Missing evidence")
            latest = max(matches, key=lambda e: stamp(e["observed_at"]))
            age = (
                at - datetime.fromisoformat(stamp(latest["observed_at"]).replace("Z", "+00:00"))
            ).total_seconds()
            if not latest["passed"] or not 0 <= age <= 86400:
                raise ValueError("Latest fresh passing evidence required")

    def transition(self, state, c):
        action = c["action"]
        self.permit(state, action)
        if action == "grant":
            obj(c, ["action", "id", "principal", "role"], ["expected_revision"])
            principal = text(c["principal"])
            if principal == "owner" or c["role"] not in {
                "researcher",
                "reviewer",
                "viewer",
                "revoked",
            }:
                raise ValueError("Invalid role grant")
            state["roles"][principal] = c["role"]
            return {"principal": principal, "role": c["role"]}
        name = text(c["name"])
        version = integer(c["version"], 1, 1000000)
        key = f"{name}:{version}"
        if action == "register":
            obj(c, ["action", "id", "name", "version", "artifact"], ["expected_revision"])
            sha = artifact(c["artifact"])
            if key in state["versions"]:
                raise ValueError("Immutable strategy version")
            state["versions"][key] = {
                "artifact": c["artifact"],
                "strategy_sha256": sha,
                "stage": "research",
                "evidence": {},
                "history": [{"stage": "research", "at": self.now()}],
            }
            return {"key": key, "strategy_sha256": sha}
        if key not in state["versions"]:
            raise ValueError("Unknown version")
        record = state["versions"][key]
        if action == "evidence":
            obj(c, ["action", "id", "name", "version", "evidence"], ["expected_revision"])
            e = obj(
                c["evidence"], ["kind", "strategy_sha256", "passed", "observed_at", "reference"]
            )
            if (
                e["kind"] not in {"verification", "validation", "paper"}
                or type(e["passed"]) is not bool
                or e["strategy_sha256"] != record["strategy_sha256"]
            ):
                raise ValueError("Evidence binding failed")
            text(e["reference"])
            stamp(e["observed_at"])
            age = (
                datetime.fromisoformat(self.now().replace("Z", "+00:00"))
                - datetime.fromisoformat(stamp(e["observed_at"]).replace("Z", "+00:00"))
            ).total_seconds()
            if not 0 <= age <= 86400:
                raise ValueError("Stale or future evidence")
            identity = digest(e)
            if any(
                old["kind"] == e["kind"]
                and stamp(old["observed_at"]) == stamp(e["observed_at"])
                and old != e
                for old in record["evidence"].values()
            ):
                raise ValueError("Same-time evidence conflict")
            record["evidence"][identity] = e
            if state["active"] == key:
                try:
                    self.require_evidence(record, ["verification", "validation", "paper"])
                except ValueError:
                    state["active"] = None
                    record["history"].append(
                        {"action": "deactivate", "reason": "evidence_gate_failed", "at": self.now()}
                    )
            return {"evidence_sha256": identity}
        if action == "promote":
            obj(c, ["action", "id", "name", "version", "stage"], ["expected_revision"])
            stages = {
                "research": ("verified", "verification"),
                "verified": ("validated", "validation"),
                "validated": ("paper", "paper"),
            }
            if record["stage"] not in stages or c["stage"] != stages[record["stage"]][0]:
                raise ValueError("Invalid lifecycle transition")
            required = {
                "verified": ["verification"],
                "validated": ["verification", "validation"],
                "paper": ["verification", "validation", "paper"],
            }[c["stage"]]
            self.require_evidence(record, required)
            record["stage"] = c["stage"]
            record["history"].append({"stage": c["stage"], "at": self.now()})
        elif action in {"activate", "retire"}:
            obj(c, ["action", "id", "name", "version", "reason"], ["expected_revision"])
            text(c["reason"])
            if action == "activate":
                if record["stage"] != "paper":
                    raise ValueError("Only paper-ready versions can activate")
                self.require_evidence(record, ["verification", "validation", "paper"])
                state["active"] = key
            else:
                record["stage"] = "retired"
                if state["active"] == key:
                    state["active"] = None
            record["history"].append({"action": action, "reason": c["reason"], "at": self.now()})
        else:
            raise ValueError("Unsupported registry action")
        return {"key": key, "stage": record["stage"], "active": state["active"]}


def analyze(request):
    return Registry().handle(request)
