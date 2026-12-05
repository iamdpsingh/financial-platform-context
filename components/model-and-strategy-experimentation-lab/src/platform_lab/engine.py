"""Immutable content-addressed local experiments over a fixed safe interpreter."""

from .common import canonical, digest, integer, obj, text
from .ml_lab import run_ml_experiment
from .protocol import artifact, decision
from .runtime import Runtime


class Lab(Runtime):
    COMPONENT = 67
    SHORT = "lab"
    INITIAL = {"objects": {}, "runs": {}}
    OPTIONS = [
        "kind",
        "body",
        "sha256",
        "artifact_sha256",
        "dataset_sha256",
        "decision_at",
        "position",
    ]

    def transition(self, state, c):
        action = c["action"]
        if action == "put":
            obj(c, ["action", "id", "kind", "body"], ["expected_revision"])
            if (
                c["kind"] not in {"dataset", "artifact"}
                or len(canonical(c["body"]).encode()) > 32768
            ):
                raise ValueError("Bounded dataset or artifact required")
            if c["kind"] == "artifact":
                artifact(c["body"])
            sha = digest(c["body"])
            existing = state["objects"].get(sha)
            if existing and existing["kind"] != c["kind"]:
                raise ValueError("Object kind conflict")
            state["objects"][sha] = {"kind": c["kind"], "body": c["body"]}
            return {"sha256": sha, "kind": c["kind"]}
        if action == "run":
            obj(
                c,
                ["action", "id", "artifact_sha256", "dataset_sha256", "decision_at", "position"],
                ["expected_revision"],
            )
            run_id = text(c["id"])
            if run_id in state["runs"]:
                raise ValueError("Immutable run")
            try:
                objects = []
                for field, kind in [("artifact_sha256", "artifact"), ("dataset_sha256", "dataset")]:
                    sha = text(c[field])
                    record = state["objects"][sha]
                    if record["kind"] != kind or digest(record["body"]) != sha:
                        raise ValueError("Object integrity")
                    objects.append(record["body"])
                compiled, history = objects
                artifact(compiled)
                result = decision(
                    compiled["spec"], history, c["decision_at"], integer(c["position"], 0, 1000000)
                )
                record = {"status": "succeeded", "result": result, "result_sha256": digest(result)}
            except (ValueError, KeyError, TypeError, ArithmeticError):
                record = {
                    "status": "failed",
                    "error_code": "invalid_or_unavailable_experiment_input",
                }
            state["runs"][run_id] = {
                **record,
                "artifact_sha256": c["artifact_sha256"],
                "dataset_sha256": c["dataset_sha256"],
                "captured_at": self.now(),
            }
            return state["runs"][run_id]
        raise ValueError("Unsupported action")


def analyze(request):
    if isinstance(request, dict) and request.get("action") == "ml-experiment":
        return run_ml_experiment(request)
    return Lab().handle(request)
