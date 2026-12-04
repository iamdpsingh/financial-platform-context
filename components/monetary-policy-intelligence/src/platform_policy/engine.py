"""Cited policy announcements and effective-time rate histories."""

import os

from .common import num, obj, precision, rows, stamp, text
from .journal import Journal


def validate(record):
    obj(record, ["id", "available_at", "payload"])
    p = record["payload"]
    obj(
        p,
        [
            "bank",
            "decision_id",
            "revision",
            "announced_at",
            "effective_at",
            "rate",
            "statement",
            "excerpts",
            "citation",
        ],
    )
    text(p["bank"])
    text(p["decision_id"])
    text(p["revision"])
    announced = stamp(p["announced_at"])
    effective = stamp(p["effective_at"])
    available = stamp(record["available_at"])
    num(p["rate"], minimum=-1, maximum=1)
    text(p["citation"], 2048)
    if (
        effective < announced
        or available < announced
        or not isinstance(p["statement"], str)
        or len(p["statement"]) > 32000
    ):
        raise ValueError("Invalid policy times/statement")
    for excerpt in rows(p["excerpts"], empty=True):
        obj(excerpt, ["quote", "topic"])
        text(excerpt["topic"])
        text(excerpt["quote"], 4000)
        if excerpt["quote"] not in p["statement"]:
            raise ValueError("Unsupported statement quotation")


@precision
def analyze(request):
    obj(request, ["action"], ["records", "known_at", "effective_at", "bank"])
    journal = Journal(os.environ.get("POLICY_ROOT", ".local/policy"), 11)
    if request["action"] == "ingest":
        for record in rows(request["records"], maximum=1000):
            validate(record)
        return {"receipts": journal.append(request["records"])}
    if request["action"] != "as-of":
        raise ValueError("Unknown action")
    known = stamp(request["known_at"])
    effective = stamp(request["effective_at"])
    bank = text(request["bank"])
    decisions = {}
    for r in journal.known(known):
        p = r["payload"]
        if p["bank"] != bank:
            continue
        previous = decisions.get(p["decision_id"])
        if previous and stamp(previous["available_at"]) == stamp(r["available_at"]):
            raise ValueError("Ambiguous decision revision")
        if previous is None or stamp(r["available_at"]) > stamp(previous["available_at"]):
            decisions[p["decision_id"]] = r
    ordered = sorted(
        decisions.values(), key=lambda r: (stamp(r["payload"]["effective_at"]), r["id"])
    )
    active = [r for r in ordered if stamp(r["payload"]["effective_at"]) <= effective]
    calendar = [r for r in ordered if stamp(r["payload"]["effective_at"]) > effective]
    if len({stamp(r["payload"]["effective_at"]) for r in ordered}) != len(ordered):
        raise ValueError("Ambiguous effective rate decisions")
    return {
        "bank": bank,
        "rate": active[-1]["payload"]["rate"] if active else None,
        "active_decision": active[-1] if active else None,
        "announced_future_decisions": calendar,
        "history": active,
        "limitation": "operator-normalized decisions; no legal/policy forecast inference",
    }
