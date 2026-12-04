"""Causal point-in-time feature panels and lookahead-leakage audits."""

from datetime import UTC, datetime, timedelta

from .common import ComponentError, stamp
from .contract import Record
from .store import PointInTime


def _shift_stamp(ts: str, lag_seconds: int) -> str:
    dt = datetime.fromisoformat(stamp(ts).replace("Z", "+00:00"))
    return stamp(dt - timedelta(seconds=lag_seconds))


def build_pit_panel(
    store: PointInTime,
    *,
    source: str,
    entity_ids: list[str],
    timestamps: list[str],
    value_field: str,
    known_lag_seconds: int = 0,
) -> dict:
    """Construct a causal panel matrix enforcing publication+capture <= decision_time - lag."""
    if not entity_ids or len(entity_ids) > 500:
        raise ComponentError("Bounded nonempty entity_ids required")
    if not timestamps or len(timestamps) > 500:
        raise ComponentError("Bounded nonempty timestamps required")
    if known_lag_seconds < 0 or known_lag_seconds > 86400 * 365:
        raise ComponentError("Invalid known_lag_seconds")

    norm_times = [stamp(t) for t in timestamps]
    if norm_times != sorted(set(norm_times)):
        raise ComponentError("Panel timestamps must be strictly increasing")

    entity_set = set(entity_ids)
    cells = []
    available_count = 0
    for ts in norm_times:
        cutoff = _shift_stamp(ts, known_lag_seconds) if known_lag_seconds else ts
        snapshot = store.as_of(known_at=cutoff, valid_at=ts, source=source, limit=10_000)
        by_entity = {
            row["source_record_id"]: row
            for row in snapshot
            if row["source_record_id"] in entity_set
        }
        for eid in entity_ids:
            rec = by_entity.get(eid)
            if rec is None:
                cells.append(
                    {
                        "timestamp": ts,
                        "entity_id": eid,
                        "available": False,
                        "value": None,
                        "record_id": None,
                        "known_at": None,
                    }
                )
            else:
                available_count += 1
                known_at = max(rec["available_at"], rec["ingested_at"])
                cells.append(
                    {
                        "timestamp": ts,
                        "entity_id": eid,
                        "available": True,
                        "value": rec["payload"].get(value_field),
                        "record_id": rec["record_id"],
                        "known_at": known_at,
                    }
                )
    total = len(entity_ids) * len(norm_times)
    return {
        "source": source,
        "value_field": value_field,
        "known_lag_seconds": known_lag_seconds,
        "total_cells": total,
        "available_cells": available_count,
        "coverage_ratio": round(available_count / total, 6),
        "cells": cells,
    }


def audit_no_leakage(
    store: PointInTime,
    *,
    observations: list[dict],
    id_field: str = "record_id",
    decision_time_field: str = "decision_time",
    strict: bool = False,
) -> dict:
    """Verify every observation cites a revision known at or before its decision_time."""
    if not isinstance(observations, list) or not observations:
        raise ComponentError("Nonempty observations list required")
    with store.db.transaction() as db:
        by_id = {
            row[0]: Record.model_validate_json(row[1])
            for row in db.execute("SELECT id, body FROM revisions").fetchall()
        }
    violations = []
    for idx, obs in enumerate(observations):
        if id_field not in obs or decision_time_field not in obs:
            violations.append({"index": idx, "reason": "missing_fields"})
            continue
        decision_at = stamp(obs[decision_time_field])
        rec_id = str(obs[id_field])
        rec = by_id.get(rec_id)
        if rec is None:
            violations.append({"index": idx, "record_id": rec_id, "reason": "unknown_record"})
            continue
        known_at = max(rec.available_at, rec.ingested_at)
        if known_at > decision_at or rec.event_time > decision_at:
            violations.append(
                {
                    "index": idx,
                    "record_id": rec_id,
                    "decision_time": decision_at,
                    "known_at": known_at,
                    "event_time": rec.event_time,
                    "reason": "lookahead_leakage",
                }
            )
    if strict and violations:
        raise ComponentError(f"Point-in-time leakage detected ({len(violations)} violations)")
    return {
        "checked": len(observations),
        "clean": len(violations) == 0,
        "violation_count": len(violations),
        "violations": violations,
        "checked_at": stamp(datetime.now(UTC)),
    }
