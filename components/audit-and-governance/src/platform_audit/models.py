"""Strict, bounded audit facts; raw request bodies and credentials are not schema fields."""

import json
from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StringConstraints,
    field_validator,
    model_validator,
)

Identifier = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9:._/@-]{0,127}$")]
Digest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
GENESIS = "0" * 64


def canonical(value):
    # This is this protocol's deterministic encoding, not a claim of RFC 8785 compliance.
    return json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


class Fact(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Entity(Fact):
    id: Identifier
    version: Identifier
    sha256: Digest | None = None

    @property
    def identity(self):
        return self.id, self.version


class Event(Fact):
    schema_version: Literal[1] = 1
    event_id: Identifier
    component_id: Annotated[StrictInt, Field(ge=1, le=78)]
    kind: Literal["audit", "lineage", "decision", "research"]
    actor: Identifier
    action: Identifier
    resource: Identifier | Literal["*"]
    occurred_at: datetime
    outcome: Literal["success", "failure", "denied", "recorded", "throttled"] = "recorded"
    correlation_id: Identifier | None = None
    inputs: list[Entity] = Field(default_factory=list, max_length=20)
    outputs: list[Entity] = Field(default_factory=list, max_length=20)
    decision: Literal["proposed", "approved", "rejected", "superseded"] | None = None
    rationale: Annotated[str, StringConstraints(min_length=1, max_length=2048)] | None = None
    source_digest: Digest | None = None
    code_commit: (
        Annotated[str, StringConstraints(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")] | None
    ) = None

    @field_validator("occurred_at")
    @classmethod
    def utc_time(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timezone-aware timestamp required")
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def coherent(self):
        ins = [ref.identity for ref in self.inputs]
        outs = [ref.identity for ref in self.outputs]
        if len(ins) != len(set(ins)) or len(outs) != len(set(outs)) or set(ins) & set(outs):
            raise ValueError("Duplicate or self-referencing entity version")
        if self.kind == "lineage" and (not self.inputs or not self.outputs):
            raise ValueError("Lineage needs inputs and outputs")
        if self.kind == "decision" and (self.decision is None or self.rationale is None):
            raise ValueError("Decision needs status and rationale")
        if self.kind != "decision" and self.decision is not None:
            raise ValueError("Decision state belongs only to decision events")
        if len(canonical(self.model_dump(mode="json")).encode()) > 65_536:
            raise ValueError("Event exceeds size limit")
        return self


class Checkpoint(Fact):
    schema_version: Literal[1] = 1
    ledger_id: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")]
    count: Annotated[StrictInt, Field(ge=0)]
    head: Digest
    signature: Digest
