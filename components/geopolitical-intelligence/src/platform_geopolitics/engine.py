"""Cited bounded geopolitical event assertions; disputed evidence remains visible."""

import os

from .common import obj, precision, rows, stamp, text
from .journal import Journal

KINDS = {"conflict", "election", "sanction", "diplomacy"}


def validate(record):
    obj(record, ["id", "available_at", "payload"])
    p = record["payload"]
    obj(
        p,
        [
            "event_id",
            "kind",
            "occurred_at",
            "countries",
            "actors",
            "assertion",
            "stance",
            "source_group",
            "citation",
        ],
    )
    text(p["event_id"])
    text(p["assertion"], 4000)
    text(p["source_group"])
    text(p["citation"], 2048)
    if (
        p["kind"] not in KINDS
        or p["stance"] not in {"supports", "disputes", "uncertain"}
        or stamp(p["occurred_at"]) > stamp(record["available_at"])
    ):
        raise ValueError("Invalid event assertion")
    for key in ["countries", "actors"]:
        values = rows(p[key], maximum=50)
        if len(values) != len(set(values)):
            raise ValueError("Duplicate geopolitical entities")
        for name in values:
            text(name)


@precision
def analyze(request):
    obj(request, ["action"], ["records", "known_at", "country"])
    journal = Journal(os.environ.get("GEOPOLITICAL_ROOT", ".local/geopolitics"), 2)
    if request["action"] == "ingest":
        for r in rows(request["records"], maximum=1000):
            validate(r)
        return {"receipts": journal.append(request["records"])}
    if request["action"] != "as-of":
        raise ValueError("Unknown action")
    groups = {}
    for r in journal.known(stamp(request["known_at"])):
        p = r["payload"]
        if request.get("country") and request["country"] not in p["countries"]:
            continue
        event = groups.setdefault(p["event_id"], [])
        event.append(r)
    output = []
    for identity, records in groups.items():
        kinds = {r["payload"]["kind"] for r in records}
        times = {stamp(r["payload"]["occurred_at"]) for r in records}
        if len(kinds) > 1 or len(times) > 1:
            raise ValueError("Conflicting event identity requires resolution")
        stances = {r["payload"]["stance"] for r in records}
        status = (
            "disputed"
            if "disputes" in stances
            else "reported"
            if "supports" in stances
            else "unresolved"
        )
        output.append(
            {
                "event_id": identity,
                "kind": next(iter(kinds)),
                "occurred_at": next(iter(times)),
                "status": status,
                "independent_supporting_groups": len(
                    {
                        r["payload"]["source_group"]
                        for r in records
                        if r["payload"]["stance"] == "supports"
                    }
                ),
                "assertions": records,
            }
        )
    return {
        "events": sorted(output, key=lambda e: (e["occurred_at"], e["event_id"])),
        "limitation": "source-linked assertions, not probability of conflict or a truth adjudication",
    }
