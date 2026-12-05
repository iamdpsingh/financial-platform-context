"""Multi-framework safe model serving (finplatform-model-v2), PSI drift monitoring, and shadow routing."""

import math
import os
import tempfile
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
import torch
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .common import canonical, sha
from .service import (
    Conflict,
    Feature,
    InputError,
    Integrity,
    Missing,
    Name,
    Number,
    Registry,
    Version,
)

V2_SCHEMA = """
CREATE TABLE IF NOT EXISTS models_v2(name TEXT, version TEXT, digest TEXT, PRIMARY KEY(name, version));
CREATE TABLE IF NOT EXISTS routes_v2(name TEXT PRIMARY KEY, stable TEXT NOT NULL, shadow TEXT, updated_at INTEGER NOT NULL);
"""


class FeatureV2(Feature):
    baseline_edges: list[Number] | None = Field(default=None, min_length=3, max_length=21)
    baseline_probs: list[Number] | None = Field(default=None, min_length=2, max_length=20)

    @model_validator(mode="after")
    def validate_baseline(self):
        if (self.baseline_edges is None) != (self.baseline_probs is None):
            raise ValueError("baseline_edges and baseline_probs must both be supplied")
        if self.baseline_edges is not None:
            if len(self.baseline_edges) != len(self.baseline_probs) + 1:
                raise ValueError("baseline_edges length must equal len(baseline_probs) + 1")
            if self.baseline_edges != sorted(self.baseline_edges) or len(
                set(self.baseline_edges)
            ) != len(self.baseline_edges):
                raise ValueError("baseline_edges must be strictly increasing")
            if (
                any(p < 0 for p in self.baseline_probs)
                or abs(sum(self.baseline_probs) - 1.0) > 1e-4
            ):
                raise ValueError("baseline_probs must sum to 1.0")
        return self


class ModelV2(BaseModel):
    """Safe multi-framework model artifact (PyTorch MLP weights or JSON tree ensemble; never pickle)."""

    model_config = ConfigDict(extra="forbid")
    format: Literal["finplatform-model-v2"] = "finplatform-model-v2"
    name: Name
    version: Version
    framework: Literal["pytorch_mlp", "tree_ensemble", "linear_v1"]
    task: Literal["regression", "binary_classification"]
    features: list[FeatureV2] = Field(min_length=1, max_length=256)
    weights_payload: dict
    labels: list[str] = Field(
        default_factory=lambda: ["negative", "positive"], min_length=2, max_length=2
    )
    training_digest: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    calibration_metrics: dict[str, float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_weights(self):
        if len({f.name for f in self.features}) != len(self.features):
            raise ValueError("Duplicate feature names")
        if self.framework == "pytorch_mlp":
            layers = self.weights_payload.get("layers")
            act = self.weights_payload.get("activation", "tanh")
            if not isinstance(layers, list) or not layers or act not in {"tanh", "relu"}:
                raise ValueError("pytorch_mlp requires nonempty layers and tanh/relu activation")
            expected_in = len(self.features)
            for layer in layers:
                w = layer.get("weight")
                b = layer.get("bias")
                if not isinstance(w, list) or not isinstance(b, list) or len(w) != len(b):
                    raise ValueError("Invalid PyTorch layer dimensions")
                if any(len(row) != expected_in for row in w):
                    raise ValueError("Layer input dimension mismatch")
                expected_in = len(w)
            if expected_in != 1:
                raise ValueError("Final PyTorch output dimension must be 1")
        elif self.framework == "tree_ensemble":
            trees = self.weights_payload.get("trees")
            if not isinstance(trees, list) or not trees:
                raise ValueError("tree_ensemble requires nonempty trees list")
            for tree in trees:
                _validate_tree(tree, len(self.features))
        else:
            w = self.weights_payload.get("weights")
            if not isinstance(w, list) or len(w) != len(self.features):
                raise ValueError("linear_v1 weights must match feature count")
        return self


def compute_psi(edges: list[float], expected_probs: list[float], values: list[float]) -> float:
    """Compute Population Stability Index (PSI) between baseline probabilities and observed values."""
    if not values:
        return 0.0
    counts, _ = np.histogram(np.asarray(values, dtype=float), bins=np.asarray(edges, dtype=float))
    # Clamp out-of-range tails into end bins so total mass sums to len(values)
    below = int(np.sum(np.asarray(values, dtype=float) < edges[0]))
    above = int(np.sum(np.asarray(values, dtype=float) > edges[-1]))
    counts[0] += below
    counts[-1] += above
    actual_probs = np.maximum(counts / len(values), 1e-6)
    exp_probs = np.maximum(np.asarray(expected_probs, dtype=float), 1e-6)
    actual_probs /= actual_probs.sum()
    exp_probs /= exp_probs.sum()
    return float(np.sum((actual_probs - exp_probs) * np.log(actual_probs / exp_probs)))


def _validate_tree(tree: dict, feature_count: int) -> None:
    fields = ("feature", "threshold", "children_left", "children_right", "value")
    if not isinstance(tree, dict) or any(not isinstance(tree.get(k), list) for k in fields):
        raise ValueError("Tree arrays required")
    size = len(tree["feature"])
    if not 1 <= size <= 4096 or any(len(tree[k]) != size for k in fields):
        raise ValueError("Invalid tree array lengths")
    for key in ("threshold", "value"):
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in tree[key]):
            raise ValueError("Finite tree values required")
    for i in range(size):
        feature, left, right = (tree[k][i] for k in ("feature", "children_left", "children_right"))
        if any(type(v) is not int for v in (feature, left, right)):
            raise ValueError("Integer tree indices required")
        if left == right == -1:
            continue
        if not (0 <= feature < feature_count and 0 <= left < size and 0 <= right < size):
            raise ValueError("Invalid tree child or feature index")
    seen = set()
    pending = [0]
    while pending:
        node = pending.pop()
        if node in seen:
            raise ValueError("Tree contains a cycle or shared child")
        seen.add(node)
        if tree["children_left"][node] != -1:
            pending.extend((tree["children_left"][node], tree["children_right"][node]))
    if len(seen) != size:
        raise ValueError("Tree contains unreachable nodes")


def _eval_tree(tree: dict, vec: list[float]) -> float:
    node = 0
    features = tree["feature"]
    thresholds = tree["threshold"]
    left = tree["children_left"]
    right = tree["children_right"]
    values = tree["value"]
    for _ in range(len(features)):
        if left[node] == right[node] == -1:
            return float(values[node])
        f_idx = int(features[node])
        node = int(left[node]) if vec[f_idx] <= float(thresholds[node]) else int(right[node])
    raise InputError("Tree traversal exceeded its node bound")


def _infer_scores(model: ModelV2, rows: list[dict[str, float]]) -> list[float]:
    expected = {f.name for f in model.features}
    matrix: list[list[float]] = []
    for row in rows:
        if set(row) != expected:
            raise InputError("Feature names do not match the model")
        vec = []
        for feat in model.features:
            val = float(row[feat.name])
            if not feat.minimum <= val <= feat.maximum:
                raise InputError(f"Feature '{feat.name}' outside model bounds")
            vec.append((val - feat.mean) / feat.scale)
        matrix.append(vec)

    if model.framework == "pytorch_mlp":
        act_name = model.weights_payload.get("activation", "tanh")
        raw_layers = model.weights_payload["layers"]
        with torch.no_grad():
            x = torch.tensor(matrix, dtype=torch.float32)
            for idx, layer_cfg in enumerate(raw_layers):
                w = torch.tensor(layer_cfg["weight"], dtype=torch.float32)
                b = torch.tensor(layer_cfg["bias"], dtype=torch.float32)
                x = x @ w.T + b
                if idx < len(raw_layers) - 1:
                    x = torch.tanh(x) if act_name == "tanh" else torch.relu(x)
            return [float(v) for v in x.squeeze(-1).tolist()]

    if model.framework == "tree_ensemble":
        lr = float(model.weights_payload.get("learning_rate", 1.0))
        base = float(model.weights_payload.get("base_score", 0.0))
        trees = model.weights_payload["trees"]
        # Tree models operate on unscaled raw values in feature order
        raw_matrix = [[float(row[f.name]) for f in model.features] for row in rows]
        return [base + lr * sum(_eval_tree(t, vec) for t in trees) for vec in raw_matrix]

    weights = [float(w) for w in model.weights_payload["weights"]]
    bias = float(model.weights_payload.get("bias", 0.0))
    return [math.fsum(x * w for x, w in zip(vec, weights, strict=True)) + bias for vec in matrix]


def _format_outputs(model: ModelV2, scores: list[float]) -> list[dict]:
    if model.task == "binary_classification":
        out = []
        for s in scores:
            prob = 1.0 / (1.0 + math.exp(-s)) if s >= 0 else math.exp(s) / (1.0 + math.exp(s))
            out.append({"probability": prob, "label": model.labels[int(prob >= 0.5)]})
        return out
    return [{"value": float(s)} for s in scores]


class RegistryV2:
    """Extension layer over Component 73 Registry supporting finplatform-model-v2, PSI drift, and shadow routing."""

    def __init__(self, registry: Registry):
        self.registry = registry
        self.v2_dir = self.registry.root / "artifacts_v2"
        self.v2_dir.mkdir(mode=0o700, exist_ok=True)
        with self.registry.db.transaction() as db:
            db.executescript(V2_SCHEMA) if False else None
            for stmt in [s.strip() for s in V2_SCHEMA.strip().split(";") if s.strip()]:
                db.execute(stmt)

    def register_v2(self, value: dict | ModelV2) -> dict:
        model = ModelV2.model_validate(value.model_dump() if isinstance(value, ModelV2) else value)
        body = canonical(model.model_dump()).encode()
        if len(body) > 262_144:
            raise InputError("Model v2 exceeds 256 KiB artifact limit")
        digest = sha(body)
        path = self.v2_dir / f"{digest}.json"
        with self.registry.db.transaction() as db:
            prior = db.execute(
                "SELECT digest FROM models_v2 WHERE name=? AND version=?",
                (model.name, model.version),
            ).fetchone()
            if prior and prior[0] != digest:
                raise Conflict("Model v2 version is immutable")
            if path.exists():
                if path.is_symlink() or sha(path.read_bytes()) != digest:
                    raise Integrity("Artifact v2 integrity failure")
            else:
                with tempfile.NamedTemporaryFile(dir=self.v2_dir, prefix=".v2-", delete=False) as h:
                    stage = Path(h.name)
                    h.write(body)
                    h.flush()
                    os.fsync(h.fileno())
                stage.chmod(0o600)
                stage.replace(path)
            db.execute(
                "INSERT OR IGNORE INTO models_v2 VALUES (?,?,?)",
                (model.name, model.version, digest),
            )
        return {
            "name": model.name,
            "version": model.version,
            "framework": model.framework,
            "digest": digest,
        }

    def _load_v2(self, db, name: str, version: str) -> tuple[ModelV2, str]:
        row = db.execute(
            "SELECT digest FROM models_v2 WHERE name=? AND version=?", (name, version)
        ).fetchone()
        if not row:
            raise Missing("Model v2 version not found")
        path = self.v2_dir / f"{row[0]}.json"
        if path.is_symlink() or not path.is_file():
            raise Integrity("Artifact v2 unavailable")
        body = path.read_bytes()
        if sha(body) != row[0]:
            raise Integrity("Artifact v2 integrity failure")
        return ModelV2.model_validate_json(body), row[0]

    def deploy_v2(self, name: str, *, stable: str, shadow: str | None = None) -> dict:
        with self.registry.db.transaction() as db:
            stable_m, _ = self._load_v2(db, name, stable)
            if shadow is not None:
                if shadow == stable:
                    raise InputError("Shadow version must differ from stable")
                shadow_m, _ = self._load_v2(db, name, shadow)
                if [f.name for f in stable_m.features] != [f.name for f in shadow_m.features]:
                    raise Conflict("Incompatible shadow feature schema")
            db.execute(
                "INSERT INTO routes_v2 VALUES (?,?,?,strftime('%s','now')) "
                "ON CONFLICT(name) DO UPDATE SET stable=excluded.stable,shadow=excluded.shadow,updated_at=excluded.updated_at",
                (name, stable, shadow),
            )
        return {"name": name, "stable": stable, "shadow": shadow}

    def describe_v2(self, name: str) -> dict:
        with self.registry.db.transaction() as db:
            versions = [
                dict(r)
                for r in db.execute(
                    "SELECT version, digest FROM models_v2 WHERE name=? ORDER BY version", (name,)
                )
            ]
            if not versions:
                raise Missing("Model v2 not found")
            route = db.execute(
                "SELECT stable, shadow FROM routes_v2 WHERE name=?", (name,)
            ).fetchone()
            return {
                "name": name,
                "versions": versions,
                "route": dict(route) if route else None,
            }

    def predict_v2(self, name: str, request_data: dict) -> dict:
        rows = request_data.get("rows", [])
        if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
            raise InputError("Bounded nonempty rows list required")
        version = request_data.get("version")
        with self.registry.db.transaction() as db:
            shadow_version = None
            if version is None:
                route = db.execute(
                    "SELECT stable, shadow FROM routes_v2 WHERE name=?", (name,)
                ).fetchone()
                if not route:
                    raise Missing("Model v2 is not deployed")
                version = route["stable"]
                shadow_version = route["shadow"]
            model, digest = self._load_v2(db, name, version)
            shadow_model = self._load_v2(db, name, shadow_version)[0] if shadow_version else None

        scores = _infer_scores(model, rows)
        outputs = _format_outputs(model, scores)

        # Compute PSI drift metrics for features that provide baseline histograms
        drift_report = {}
        for feat in model.features:
            if feat.baseline_edges is not None and feat.baseline_probs is not None:
                vals = [float(r[feat.name]) for r in rows]
                psi = compute_psi(feat.baseline_edges, feat.baseline_probs, vals)
                drift_report[feat.name] = {
                    "psi": psi,
                    "status": "alert" if psi >= 0.25 else "warning" if psi >= 0.1 else "ok",
                }

        shadow_summary = None
        if shadow_model is not None:
            shadow_scores = _infer_scores(shadow_model, rows)
            mean_abs_diff = float(np.mean(np.abs(np.asarray(scores) - np.asarray(shadow_scores))))
            shadow_summary = {
                "version": shadow_model.version,
                "mean_abs_score_diff": mean_abs_diff,
                "outputs": _format_outputs(shadow_model, shadow_scores),
            }

        return {
            "request_id": request_data.get("request_id", "batch"),
            "name": name,
            "version": version,
            "framework": model.framework,
            "artifact_digest": digest,
            "outputs": outputs,
            "drift": drift_report,
            "shadow": shadow_summary,
        }
