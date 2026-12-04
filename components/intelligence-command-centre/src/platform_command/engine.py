"""Authorized supplied component snapshots, freshness and bounded access events."""

from datetime import datetime

from .common import canonical, digest, integer, obj, precision, rows, stamp, text
from .runtime import Runtime


class Centre(Runtime):
    COMPONENT = 78
    SHORT = "command"
    INITIAL = {
        "policies": {"owner": list(range(1, 79))},
        "snapshots": {},
        "events": [],
        "dropped_events": 0,
        "max_age_seconds": 300,
    }
    OPTIONS = ["policies", "max_age_seconds", "snapshot", "path", "outcome", "subject"]

    def authorize(self, r):
        state = self.store.snapshot()["state"]
        if self.principal == "owner":
            return
        if self.principal not in state["policies"] or r["action"] not in {"view", "access"}:
            raise ValueError("Command centre access denied")

    @precision
    def handle(self, r):
        if r.get("action") == "view":
            obj(r, ["action"])
            self.authorize(r)
            state = self.store.snapshot()["state"]
            allowed = state["policies"][self.principal]
            visible = []
            now = datetime.fromisoformat(self.now().replace("Z", "+00:00"))
            for identity, record in sorted(
                state["snapshots"].items(), key=lambda pair: int(pair[0])
            ):
                if int(identity) not in allowed:
                    continue
                age = (
                    now - datetime.fromisoformat(record["observed_at"].replace("Z", "+00:00"))
                ).total_seconds()
                status = record["status"] if 0 <= age <= state["max_age_seconds"] else "stale"
                visible.append({**record, "freshness": status, "age_seconds": max(0, age)})
            return {
                "principal": self.principal,
                "observed_at": self.now(),
                "components": visible,
                "counts": {
                    label: sum(r["freshness"] == label for r in visible)
                    for label in ["healthy", "degraded", "unavailable", "stale"]
                },
                "mode": "Read-only local snapshots; no live trading controls",
            }
        return super().handle(r)

    def transition(self, state, c):
        action = c["action"]
        if action == "configure":
            obj(c, ["action", "id", "policies", "max_age_seconds"], ["expected_revision"])
            if self.principal != "owner":
                raise ValueError("Owner configuration required")
            policies = {"owner": list(range(1, 79))}
            for p in rows(c["policies"], 100):
                obj(p, ["principal", "components"])
                name = text(p["principal"])
                if name in policies:
                    raise ValueError("Duplicate policy principal")
                policies[name] = sorted(
                    {integer(v, 1, 78) for v in rows(p["components"], 78, empty=True)}
                )
            state["policies"] = policies
            state["max_age_seconds"] = integer(c["max_age_seconds"], 1, 86400)
            return {"configured": True}
        if action == "ingest":
            obj(c, ["action", "id", "snapshot"], ["expected_revision"])
            if self.principal != "owner":
                raise ValueError("Owner import required")
            snap = obj(
                c["snapshot"],
                ["component_id", "name", "observed_at", "status", "payload", "source_sha256"],
            )
            identity = integer(snap["component_id"], 1, 78)
            text(snap["name"])
            at = stamp(snap["observed_at"])
            if (
                snap["status"] not in {"healthy", "degraded", "unavailable"}
                or at > self.now()
                or digest(snap["payload"]) != snap["source_sha256"]
                or len(canonical(snap["payload"]).encode()) > 32768
            ):
                raise ValueError("Bounded source-matching available snapshot required")
            prior = state["snapshots"].get(str(identity))
            if prior and (
                at < prior["observed_at"]
                or at == prior["observed_at"]
                and prior != {**snap, "observed_at": at}
            ):
                raise ValueError("Snapshot regression or same-time conflict")
            state["snapshots"][str(identity)] = {**snap, "observed_at": at}
            return {"component_id": identity, "imported": True}
        obj(c, ["action", "id", "path", "outcome", "subject"], ["expected_revision"])
        if action != "access" or c["outcome"] not in {"allowed", "denied", "unavailable"}:
            raise ValueError("Typed access event required")
        text(c["path"], 256)
        text(c["subject"])
        if self.principal != "owner" and (
            c["subject"] != self.principal or self.principal not in state["policies"]
        ):
            raise ValueError("Bound access subject required")
        state["events"].append(
            {
                "principal": c["subject"],
                "path": c["path"],
                "outcome": c["outcome"],
                "at": self.now(),
            }
        )
        if len(state["events"]) > 1000:
            state["events"].pop(0)
            state["dropped_events"] += 1
        return {"recorded": True}


def analyze(request):
    return Centre().handle(request)
