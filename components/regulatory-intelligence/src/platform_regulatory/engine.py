"""Versioned operator-normalized regulatory notices and evidence-preserving text diffs."""

import difflib
import os

from .common import obj, precision, rows, stamp, text
from .journal import Journal


def validate(record):
    obj(record, ["id", "available_at", "payload"])
    p = record["payload"]
    obj(
        p,
        [
            "rule_id",
            "jurisdiction",
            "revision",
            "published_at",
            "effective_at",
            "status",
            "text",
            "citation",
        ],
    )
    text(p["rule_id"])
    text(p["jurisdiction"])
    text(p["revision"])
    text(p["citation"], 2048)
    if (
        p["status"] not in {"proposed", "adopted", "withdrawn"}
        or stamp(p["published_at"]) > stamp(record["available_at"])
        or not isinstance(p["text"], str)
        or not 1 <= len(p["text"]) <= 30000
    ):
        raise ValueError("Invalid regulatory notice")
    if p["effective_at"] is not None:
        stamp(p["effective_at"])
    if p["status"] == "adopted" and p["effective_at"] is None:
        raise ValueError("Explicit adopted effective time required")


@precision
def analyze(request):
    obj(request, ["action"], ["records", "known_at", "effective_at", "jurisdiction"])
    journal = Journal(os.environ.get("REGULATORY_ROOT", ".local/regulatory"), 6)
    if request["action"] == "ingest":
        for r in rows(request["records"], maximum=1000):
            validate(r)
        return {"receipts": journal.append(request["records"])}
    if request["action"] != "as-of":
        raise ValueError("Unknown action")
    groups = {}
    cutoff = stamp(request["known_at"])
    effective = stamp(request["effective_at"])
    jurisdiction = text(request["jurisdiction"])
    for r in journal.known(cutoff):
        p = r["payload"]
        if p["jurisdiction"] == jurisdiction:
            groups.setdefault(p["rule_id"], []).append(r)
    result = []
    for identity, records in groups.items():
        records.sort(key=lambda r: stamp(r["available_at"]))
        if len({stamp(r["available_at"]) for r in records}) != len(records):
            raise ValueError("Ambiguous simultaneous rule versions")
        latest = records[-1]
        p = latest["payload"]
        changes = []
        for old, new in zip(records, records[1:], strict=False):
            changes.append(
                {
                    "from": old["id"],
                    "to": new["id"],
                    "diff": list(
                        difflib.unified_diff(
                            old["payload"]["text"].splitlines(),
                            new["payload"]["text"].splitlines(),
                            lineterm="",
                        )
                    ),
                }
            )
        active = p["status"] == "adopted" and stamp(p["effective_at"]) <= effective
        result.append(
            {
                "rule_id": identity,
                "latest_notice": latest,
                "effective_under_supplied_status": active,
                "changes": changes,
            }
        )
    return {
        "rules": result,
        "limitation": "operator-normalized notice history, not legal advice or automatic jurisdiction-wide compliance determination",
    }
