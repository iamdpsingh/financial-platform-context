"""Immutable graph snapshots, explicit aliases and evidence-qualified temporal edges."""

import os
import unicodedata
from collections import deque

from .analytics import analyze_graph_metrics
from .common import integer, obj, precision, rows, stamp, text
from .journal import Journal

TYPES = {"company", "country", "institution", "asset", "event", "person"}
RELATIONS = {"located_in", "owns", "supplies", "affects", "issued_by", "participates_in"}


def normalize(value):
    return unicodedata.normalize("NFKC", text(value)).casefold().strip()


def validate(snapshot):
    obj(snapshot, ["entities", "edges"])
    entities = {}
    for entity in rows(snapshot["entities"], maximum=1000):
        obj(entity, ["id", "kind", "name", "aliases"])
        identity = text(entity["id"])
        text(entity["name"])
        if identity in entities or entity["kind"] not in TYPES:
            raise ValueError("Unique typed graph entities required")
        for alias in rows(entity["aliases"], maximum=20, empty=True):
            text(alias)
        entities[identity] = entity
    edges = set()
    for edge in rows(snapshot["edges"], maximum=5000, empty=True):
        obj(
            edge,
            [
                "id",
                "source",
                "target",
                "relation",
                "valid_from",
                "valid_to",
                "available_at",
                "citation",
                "stance",
            ],
        )
        identity = text(edge["id"])
        start = stamp(edge["valid_from"])
        end = None if edge["valid_to"] is None else stamp(edge["valid_to"])
        stamp(edge["available_at"])
        text(edge["citation"], 2048)
        if (
            identity in edges
            or edge["source"] not in entities
            or edge["target"] not in entities
            or edge["relation"] not in RELATIONS
            or edge["stance"] not in {"asserted", "disputed"}
            or end is not None
            and end <= start
        ):
            raise ValueError("Invalid typed/evidenced temporal edge")
        edges.add(identity)
    return entities


@precision
def analyze(request):
    obj(
        request,
        ["action"],
        [
            "record",
            "known_at",
            "effective_at",
            "alias",
            "start",
            "target",
            "max_depth",
            "relations",
            "include_disputed",
        ],
    )
    journal = Journal(os.environ.get("GRAPH_ROOT", ".local/graph"), 9)
    if request["action"] == "ingest":
        record = request["record"]
        obj(record, ["id", "available_at", "payload"])
        validate(record["payload"])
        return {"receipts": journal.append([record])}
    if request["action"] not in {"query", "analytics"}:
        raise ValueError("Unknown action")
    known = stamp(request["known_at"])
    records = journal.known(known)
    if not records:
        return {"entities": [], "edges": [], "matches": [], "paths": []}
    records.sort(key=lambda r: stamp(r["available_at"]))
    if len(records) > 1 and stamp(records[-1]["available_at"]) == stamp(
        records[-2]["available_at"]
    ):
        raise ValueError("Ambiguous graph snapshot")
    record = records[-1]
    snapshot = record["payload"]
    entities = validate(snapshot)
    effective = stamp(request["effective_at"])
    relations = request.get("relations", sorted(RELATIONS))
    rows(relations, maximum=len(RELATIONS))
    if set(relations) - RELATIONS:
        raise ValueError("Unknown relationship filter")
    edges = [
        e
        for e in snapshot["edges"]
        if e["relation"] in relations
        and stamp(e["available_at"]) <= known
        and stamp(e["valid_from"]) <= effective
        and (e["valid_to"] is None or effective < stamp(e["valid_to"]))
    ]
    if request["action"] == "analytics":
        return {
            "snapshot_id": record["id"],
            "snapshot_sha256": record["sha256"],
            **analyze_graph_metrics(
                entities,
                edges,
                include_disputed=bool(request.get("include_disputed", False)),
                start=request.get("start"),
                target=request.get("target"),
            ),
        }
    matches = []
    if "alias" in request:
        alias = normalize(request["alias"])
        matches = sorted(
            identity
            for identity, e in entities.items()
            if alias in {normalize(e["name"]), *(normalize(a) for a in e["aliases"])}
        )
    paths = []
    if "start" in request:
        start = request["start"]
        target = request["target"]
        depth = integer(request.get("max_depth", 3), 1, 6)
        if start not in entities or target not in entities:
            raise ValueError("Unknown explicit path endpoint")
        queue = deque([(start, [], {start})])
        expanded = 0
        while queue:
            current, path, visited = queue.popleft()
            expanded += 1
            if expanded > 10000:
                raise ValueError("Path exploration bound exceeded")
            if current == target:
                paths.append(path)
            if len(path) >= depth or len(paths) >= 100:
                continue
            for edge in edges:
                if edge["source"] == current and edge["target"] not in visited:
                    queue.append((edge["target"], path + [edge], visited | {edge["target"]}))
    return {
        "snapshot_id": record["id"],
        "snapshot_sha256": record["sha256"],
        "entities": list(entities.values()),
        "edges": edges,
        "matches": matches,
        "resolution": "ambiguous" if len(matches) > 1 else "resolved" if matches else "unresolved",
        "paths": paths,
        "limitation": "explicit identities only; disputed edges retain their stance and are not facts inferred by a language model",
    }
