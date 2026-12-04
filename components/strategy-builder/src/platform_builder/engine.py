"""Build and interpret safe data-only artifacts; never generate arbitrary code."""

from .common import digest, obj, precision
from .protocol import artifact, decision, specification


@precision
def analyze(r):
    if r.get("action") == "build":
        obj(r, ["action", "spec"])
        compiled = {
            "schema": "safe-strategy-v1",
            "spec": r["spec"],
            "spec_sha256": specification(r["spec"]),
        }
        return {"artifact": compiled, "artifact_sha256": digest(compiled)}
    obj(r, ["action", "artifact", "history", "decision_at", "position"])
    if r["action"] != "run":
        raise ValueError("Unsupported builder action")
    sha = artifact(r["artifact"])
    return {
        "artifact_sha256": sha,
        "history_sha256": digest(r["history"]),
        **decision(r["artifact"]["spec"], r["history"], r["decision_at"], r["position"]),
    }
