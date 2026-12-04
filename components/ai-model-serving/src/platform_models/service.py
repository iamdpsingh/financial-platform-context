"""Safe JSON linear/logistic artifacts, atomic rollout, reproducible idempotent inference."""

import json
import math
import os
import secrets
import tempfile
import time
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .common import ComponentError, Database, canonical, sha

Name = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]
Version = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")]
Number = Annotated[float, Field(strict=True, allow_inf_nan=False, ge=-1e12, le=1e12)]
SCHEMA = """
CREATE TABLE models(name TEXT,version TEXT,digest TEXT,PRIMARY KEY(name,version));
CREATE TABLE routes(name TEXT,revision INTEGER,config TEXT,PRIMARY KEY(name,revision));
CREATE TABLE receipts(name TEXT,request_id TEXT,digest TEXT,response TEXT,PRIMARY KEY(name,request_id));
CREATE TABLE metrics(status TEXT PRIMARY KEY,count INTEGER,total_ms REAL);
"""


class ServingError(ComponentError):
    status = 400


class Conflict(ServingError):
    status = 409


class Missing(ServingError):
    status = 404


class Integrity(ServingError):
    status = 503


class Deadline(ServingError):
    status = 504


class InputError(ServingError):
    status = 422


class Feature(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    minimum: Number = -1e12
    maximum: Number = 1e12
    mean: Number = 0.0
    scale: Annotated[float, Field(strict=True, allow_inf_nan=False, ge=1e-12, le=1e12)] = 1.0

    @model_validator(mode="after")
    def bounds(self):
        if self.minimum > self.maximum:
            raise ValueError("Inverted feature bounds")
        return self


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")
    format: Literal["finplatform-linear-v1"] = "finplatform-linear-v1"
    name: Name
    version: Version
    task: Literal["linear_regression", "binary_logistic"]
    features: list[Feature] = Field(min_length=1, max_length=128)
    weights: list[Number] = Field(min_length=1, max_length=128)
    bias: Number = 0.0
    labels: list[str] = Field(
        default_factory=lambda: ["negative", "positive"], min_length=2, max_length=2
    )
    training_source: str = Field(min_length=1, max_length=128)
    training_digest: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]

    @model_validator(mode="after")
    def compatible(self):
        if (
            len(self.features) != len(self.weights)
            or len({f.name for f in self.features}) != len(self.features)
            or self.labels[0] == self.labels[1]
            or any(not 1 <= len(label) <= 64 for label in self.labels)
        ):
            raise ValueError("Invalid model schema")
        return self

    def input_contract(self):
        return {
            "task": self.task,
            "features": sorted((f.name, f.minimum, f.maximum) for f in self.features),
            "labels": self.labels if self.task == "binary_logistic" else [],
        }


class Prediction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")]
    rows: list[dict[str, Number]] = Field(min_length=1, max_length=1000)
    version: Version | None = None
    timeout_ms: int = Field(default=1000, ge=1, le=5000, strict=True)


def initialize_token(root):
    root = Path(root)
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    if root.stat().st_mode & 0o077:
        raise ComponentError("Private model root required")
    path = root / "api.key"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(secrets.token_urlsafe(32))
    return path


def read_token(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise ComponentError("Private API key file required")
    value = path.read_text().strip()
    if len(value) != 43:
        raise ComponentError("Invalid API key")
    return value


class Registry:
    def __init__(self, root=".local/models", *, clock=time.monotonic):
        self.root = Path(root)
        self.db = Database(self.root / "catalog.db", 73, SCHEMA)
        self.clock = clock
        (self.root / "artifacts").mkdir(mode=0o700, exist_ok=True)

    def register(self, value):
        model = Model.model_validate(value.model_dump() if isinstance(value, Model) else value)
        body = canonical(model.model_dump()).encode()
        if len(body) > 65_536:
            raise InputError("Model exceeds artifact limit")
        digest = sha(body)
        path = self.root / "artifacts" / (digest + ".json")
        with self.db.transaction() as db:
            prior = db.execute(
                "SELECT digest FROM models WHERE name=? AND version=?", (model.name, model.version)
            ).fetchone()
            if prior and prior[0] != digest:
                raise Conflict("Model version is immutable")
            if path.exists():
                if path.is_symlink() or sha(path.read_bytes()) != digest:
                    raise Integrity("Artifact integrity failure")
            else:
                with tempfile.NamedTemporaryFile(
                    dir=path.parent, prefix=".stage-", delete=False
                ) as handle:
                    stage = Path(handle.name)
                    handle.write(body)
                    handle.flush()
                    os.fsync(handle.fileno())
                stage.replace(path)
            db.execute(
                "INSERT OR IGNORE INTO models VALUES (?,?,?)", (model.name, model.version, digest)
            )
        return {"name": model.name, "version": model.version, "digest": digest}

    def _load(self, db, name, version):
        row = db.execute(
            "SELECT digest FROM models WHERE name=? AND version=?", (name, version)
        ).fetchone()
        if not row:
            raise Missing("Model version not found")
        path = self.root / "artifacts" / (row[0] + ".json")
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 65_536:
            raise Integrity("Artifact unavailable")
        body = path.read_bytes()
        if sha(body) != row[0]:
            raise Integrity("Artifact integrity failure")
        model = Model.model_validate_json(body)
        if model.name != name or model.version != version:
            raise Integrity("Artifact identity mismatch")
        return model, row[0]

    def _route(self, db, name):
        row = db.execute(
            "SELECT revision,config FROM routes WHERE name=? ORDER BY revision DESC LIMIT 1",
            (name,),
        ).fetchone()
        if not row:
            raise Missing("Model is not deployed")
        return row["revision"], json.loads(row["config"])

    def _validate_route(self, db, name, stable, canary, percent):
        model, _ = self._load(db, name, stable)
        if (canary is None and percent != 0) or (
            canary is not None and (not 1 <= percent <= 99 or canary == stable)
        ):
            raise InputError("Invalid canary rollout")
        if canary:
            other, _ = self._load(db, name, canary)
            if model.input_contract() != other.input_contract():
                raise Conflict("Incompatible canary input contract")
        return {"stable": stable, "canary": canary, "percent": percent}

    def deploy(self, name, stable, *, canary=None, percent=0, expected_revision=0):
        if type(percent) is not int or type(expected_revision) is not int or expected_revision < 0:
            raise InputError("Invalid deployment revision")
        with self.db.transaction() as db:
            row = db.execute("SELECT MAX(revision) FROM routes WHERE name=?", (name,)).fetchone()
            revision = row[0] or 0
            if revision != expected_revision:
                raise Conflict("Deployment revision changed")
            config = self._validate_route(db, name, stable, canary, percent)
            db.execute("INSERT INTO routes VALUES (?,?,?)", (name, revision + 1, canonical(config)))
            return {"revision": revision + 1, **config}

    def rollback(self, name, expected_revision):
        with self.db.transaction() as db:
            revision, _ = self._route(db, name)
            if revision != expected_revision:
                raise Conflict("Deployment revision changed")
            row = db.execute(
                "SELECT config FROM routes WHERE name=? AND revision<? ORDER BY revision DESC LIMIT 1",
                (name, revision),
            ).fetchone()
            if not row:
                raise Conflict("No previous deployment")
            config = json.loads(row[0])
            self._validate_route(db, name, **config)
            db.execute("INSERT INTO routes VALUES (?,?,?)", (name, revision + 1, canonical(config)))
            return {"revision": revision + 1, **config}

    def describe(self, name):
        with self.db.transaction() as db:
            versions = [
                dict(r)
                for r in db.execute(
                    "SELECT version,digest FROM models WHERE name=? ORDER BY version", (name,)
                )
            ]
            if not versions:
                raise Missing("Model not found")
            try:
                revision, route = self._route(db, name)
            except Missing:
                revision, route = 0, None
            return {"name": name, "versions": versions, "revision": revision, "route": route}

    def predict(self, name, value):
        request = Prediction.model_validate(
            value.model_dump() if isinstance(value, Prediction) else value
        )
        started = self.clock()
        deadline = started + request.timeout_ms / 1000
        digest = sha({"rows": request.rows, "version": request.version})
        try:
            with self.db.transaction(timeout=request.timeout_ms / 1000) as db:
                existing = db.execute(
                    "SELECT digest,response FROM receipts WHERE name=? AND request_id=?",
                    (name, request.request_id),
                ).fetchone()
                if existing:
                    if existing[0] != digest:
                        raise Conflict("Request identifier conflicts with earlier input")
                    return json.loads(existing[1])
                revision = 0
                if request.version:
                    version = request.version
                else:
                    revision, route = self._route(db, name)
                    bucket = int(sha(request.request_id.encode()), 16) % 100
                    version = (
                        route["canary"]
                        if route["canary"] and bucket < route["percent"]
                        else route["stable"]
                    )
                model, artifact_digest = self._load(db, name, version)
                expected = {f.name for f in model.features}
                outputs = []
                for row in request.rows:
                    if self.clock() >= deadline:
                        raise Deadline("Inference deadline exceeded")
                    if set(row) != expected:
                        raise InputError("Feature names do not match the model")
                    values = []
                    for feature, weight in zip(model.features, model.weights, strict=True):
                        x = row[feature.name]
                        if not feature.minimum <= x <= feature.maximum:
                            raise InputError("Feature is outside model bounds")
                        values.append(((x - feature.mean) / feature.scale) * weight)
                    score = math.fsum(values) + model.bias
                    if model.task == "binary_logistic":
                        probability = (
                            1 / (1 + math.exp(-score))
                            if score >= 0
                            else math.exp(score) / (1 + math.exp(score))
                        )
                        outputs.append(
                            {
                                "probability": probability,
                                "label": model.labels[int(probability >= 0.5)],
                            }
                        )
                    else:
                        outputs.append({"value": score})
                if self.clock() >= deadline:
                    raise Deadline("Inference deadline exceeded")
                result = {
                    "request_id": request.request_id,
                    "name": name,
                    "version": version,
                    "artifact_digest": artifact_digest,
                    "route_revision": revision,
                    "outputs": outputs,
                }
                db.execute(
                    "INSERT INTO receipts VALUES (?,?,?,?)",
                    (name, request.request_id, digest, canonical(result)),
                )
                elapsed = max(0, (self.clock() - started) * 1000)
                db.execute(
                    "INSERT INTO metrics VALUES ('success',1,?) ON CONFLICT(status) DO UPDATE SET count=count+1,total_ms=total_ms+excluded.total_ms",
                    (elapsed,),
                )
                return result
        except ServingError:
            with self.db.transaction() as db:
                db.execute(
                    "INSERT INTO metrics VALUES ('error',1,0) ON CONFLICT(status) DO UPDATE SET count=count+1"
                )
            raise

    def metrics(self):
        with self.db.transaction() as db:
            rows = [dict(r) for r in db.execute("SELECT * FROM metrics ORDER BY status")]
        return {"requests": rows}
