"""Loss-limited adapter for component 75 /v1/audit JSON records."""

import hashlib
import math
from datetime import UTC, datetime

from pydantic import TypeAdapter

from platform_audit.ledger import AuditError
from platform_audit.models import Event, Identifier, canonical

OUTCOMES = {"allowed": "success", "denied": "denied", "throttled": "throttled"}


def convert(rows, instance):
    TypeAdapter(Identifier).validate_python(instance)
    # Instance is an unambiguous namespace segment, not an arbitrary colon-delimited prefix.
    if ":" in instance or "/" in instance or len(instance) > 48:
        raise AuditError("Invalid IAM source instance")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise AuditError("IAM batch must contain 1–1000 source records")
    result, previous = [], None
    for row in rows:
        if not isinstance(row, dict) or set(row) != {
            "id",
            "occurred",
            "actor",
            "action",
            "resource",
            "outcome",
        }:
            raise AuditError("Invalid IAM source schema")
        event_id, occurred = row["id"], row["occurred"]
        if (
            type(event_id) is not int
            or event_id < 1
            or (previous is not None and event_id != previous + 1)
        ):
            raise AuditError("IAM source sequence is missing, duplicated, or reordered")
        if type(occurred) not in (int, float) or not math.isfinite(occurred):
            raise AuditError("Invalid IAM source timestamp")
        if row["outcome"] not in OUTCOMES:
            raise AuditError("Unknown IAM source outcome")
        try:
            timestamp = datetime.fromtimestamp(occurred, UTC)
        except (ValueError, OverflowError, OSError) as exc:
            raise AuditError("Invalid IAM source timestamp") from exc
        result.append(
            Event(
                event_id=f"iam75:{instance}:{event_id}",
                component_id=75,
                kind="audit",
                actor=row["actor"] if row["actor"] is not None else "unknown",
                action=row["action"],
                resource=row["resource"],
                occurred_at=timestamp,
                outcome=OUTCOMES[row["outcome"]],
                correlation_id=f"iam75:{instance}",
                source_digest=hashlib.sha256(canonical(row).encode()).hexdigest(),
            )
        )
        previous = event_id
    return result
