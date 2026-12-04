"""Single-host append-only audit protocol, integrity verification, and provenance queries."""

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import uuid
from collections import defaultdict, deque
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path

from platform_audit.models import GENESIS, Checkpoint, Entity, Event, canonical


class AuditError(ValueError):
    """Messages never include user payloads or secret key material."""


class IntegrityError(AuditError):
    pass


SCHEMA = """
CREATE TABLE metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE events (
    seq INTEGER PRIMARY KEY,
    event_id TEXT NOT NULL UNIQUE,
    event_json TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    previous_hash TEXT NOT NULL,
    record_hash TEXT NOT NULL
);
"""


def private_existing(path: Path):
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise AuditError("Expected a regular private file with mode 0600")
    if path.parent.stat().st_mode & 0o077:
        raise AuditError("Data directory must have mode 0700")


def create_private(path: Path, content=b""):
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    if path.parent.stat().st_mode & 0o077:
        raise AuditError("Data directory must have mode 0700")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(content)


def signature(key, purpose, payload):
    return hmac.new(key, (purpose + "\n" + canonical(payload)).encode(), hashlib.sha256).hexdigest()


def graph(events):
    nodes, producers, edges = {}, {}, []
    adjacent = defaultdict(set)
    indegree = {}
    for event in events:
        for ref in event.inputs + event.outputs:
            previous = nodes.get(ref.identity)
            if previous and previous.sha256 and ref.sha256 and previous.sha256 != ref.sha256:
                raise AuditError("Entity version has conflicting content digests")
            if previous is None or ref.sha256:
                nodes[ref.identity] = ref
            indegree.setdefault(ref.identity, 0)
        for output in event.outputs:
            if output.identity in producers:
                raise AuditError("Entity version already has a producing event")
            producers[output.identity] = event.event_id
            for source in event.inputs:
                edges.append((source.identity, output.identity, event.event_id))
                if output.identity not in adjacent[source.identity]:
                    adjacent[source.identity].add(output.identity)
                    indegree[output.identity] += 1
    pending = deque(node for node, degree in indegree.items() if degree == 0)
    seen = 0
    while pending:
        node = pending.popleft()
        seen += 1
        for child in adjacent[node]:
            indegree[child] -= 1
            if indegree[child] == 0:
                pending.append(child)
    if seen != len(nodes):
        raise AuditError("Entity lineage contains a cycle")
    return nodes, producers, edges


class Ledger:
    def __init__(self, database: Path, key_file: Path, *, clock=None):
        self.database, self.key_file = Path(database), Path(key_file)
        private_existing(self.database)
        private_existing(self.key_file)
        self.key = self.key_file.read_bytes()
        if len(self.key) != 32:
            raise AuditError("Invalid ledger key")
        self.clock = clock or (lambda: datetime.now(UTC))
        with self.transaction() as db:
            metadata = dict(db.execute("SELECT name,value FROM metadata"))
            self.ledger_id = metadata.get("ledger_id", "")
            self._metadata(db)
            self._read(db)

    @classmethod
    def initialize(cls, database, key_file):
        database, key_file = Path(database), Path(key_file)
        if database.resolve() == key_file.resolve() or database.exists() or key_file.exists():
            raise AuditError("Initialization requires distinct new database and key files")
        key = secrets.token_bytes(32)
        create_private(key_file, key)
        create_private(database)
        with closing(sqlite3.connect(database)) as db, db:
            db.executescript(SCHEMA)
            ledger_id = uuid.uuid4().hex
            db.executemany(
                "INSERT INTO metadata VALUES (?,?)",
                [
                    ("schema_version", "1"),
                    ("ledger_id", ledger_id),
                    (
                        "key_check",
                        signature(
                            key, "metadata-v1", {"schema_version": "1", "ledger_id": ledger_id}
                        ),
                    ),
                ],
            )
        return cls(database, key_file)

    @contextmanager
    def transaction(self, *, write=False):
        private_existing(self.database)
        with closing(sqlite3.connect(self.database, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise

    def _metadata(self, db):
        metadata = dict(db.execute("SELECT name,value FROM metadata"))
        expected = signature(
            self.key, "metadata-v1", {"schema_version": "1", "ledger_id": self.ledger_id}
        )
        if (
            metadata.get("schema_version") != "1"
            or metadata.get("ledger_id") != self.ledger_id
            or not hmac.compare_digest(metadata.get("key_check", ""), expected)
        ):
            raise IntegrityError("Ledger metadata or key verification failed")

    def _hash(self, seq, event_id, body, recorded_at, previous):
        return signature(
            self.key,
            "record-v1",
            {
                "ledger_id": self.ledger_id,
                "seq": seq,
                "event_id": event_id,
                "event": json.loads(body),
                "recorded_at": recorded_at,
                "previous_hash": previous,
            },
        )

    def _read(self, db):
        self._metadata(db)
        previous, records = GENESIS, []
        for expected_seq, row in enumerate(db.execute("SELECT * FROM events ORDER BY seq"), 1):
            if row["seq"] != expected_seq or row["previous_hash"] != previous:
                raise IntegrityError(f"Missing or reordered event at sequence {expected_seq}")
            try:
                event = Event.model_validate_json(row["event_json"])
                body = canonical(event.model_dump(mode="json"))
                recorded = datetime.fromisoformat(row["recorded_at"])
                if (
                    recorded.tzinfo is None
                    or body != row["event_json"]
                    or event.event_id != row["event_id"]
                ):
                    raise ValueError("Invalid envelope")
                expected_hash = self._hash(
                    row["seq"], row["event_id"], body, row["recorded_at"], previous
                )
            except (ValueError, TypeError) as exc:
                raise IntegrityError(f"Invalid event envelope at sequence {expected_seq}") from exc
            if not hmac.compare_digest(expected_hash, row["record_hash"]):
                raise IntegrityError(f"Event authentication failed at sequence {expected_seq}")
            records.append(
                {
                    "seq": row["seq"],
                    "event": event.model_dump(mode="json"),
                    "recorded_at": row["recorded_at"],
                    "previous_hash": previous,
                    "record_hash": row["record_hash"],
                }
            )
            previous = row["record_hash"]
        graph([Event.model_validate(r["event"]) for r in records])
        return records

    def _append(self, db, events, *, importer=False):
        records = self._read(db)
        existing = {r["event"]["event_id"]: r for r in records}
        receipts = []
        for event in events:
            event = Event.model_validate(
                event.model_dump(mode="json") if isinstance(event, Event) else event
            )
            if event.event_id.startswith("iam75:") and not importer:
                raise AuditError("IAM import event namespace is reserved")
            body = event.model_dump(mode="json")
            prior = existing.get(event.event_id)
            if prior:
                if prior["event"] != body:
                    raise AuditError("Event identifier conflicts with an existing event")
                receipts.append(
                    {
                        "seq": prior["seq"],
                        "event_id": event.event_id,
                        "record_hash": prior["record_hash"],
                        "duplicate": True,
                    }
                )
                continue
            now = self.clock()
            if now.tzinfo is None or now.utcoffset() is None:
                raise AuditError("Recorder clock must be timezone aware")
            recorded_at = now.astimezone(UTC).isoformat()
            seq = len(records) + 1
            previous = records[-1]["record_hash"] if records else GENESIS
            event_json = canonical(body)
            head = self._hash(seq, event.event_id, event_json, recorded_at, previous)
            db.execute(
                "INSERT INTO events VALUES (?,?,?,?,?,?)",
                (seq, event.event_id, event_json, recorded_at, previous, head),
            )
            record = {
                "seq": seq,
                "event": body,
                "recorded_at": recorded_at,
                "previous_hash": previous,
                "record_hash": head,
            }
            records.append(record)
            existing[event.event_id] = record
            receipts.append(
                {"seq": seq, "event_id": event.event_id, "record_hash": head, "duplicate": False}
            )
        graph([Event.model_validate(r["event"]) for r in records])
        return receipts

    def append(self, events):
        if not 1 <= len(events) <= 1000:
            raise AuditError("Batch must contain 1–1000 events")
        with self.transaction(write=True) as db:
            return self._append(db, events)

    def records(
        self,
        *,
        after=0,
        limit=100,
        component_id=None,
        kind=None,
        actor=None,
        resource=None,
        correlation_id=None,
    ):
        if (
            isinstance(after, bool)
            or not isinstance(after, int)
            or after < 0
            or isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 1000
        ):
            raise AuditError("Invalid query pagination")
        filters = {
            "component_id": component_id,
            "kind": kind,
            "actor": actor,
            "resource": resource,
            "correlation_id": correlation_id,
        }
        with self.transaction() as db:
            records = self._read(db)
            return [
                r
                for r in records
                if r["seq"] > after
                and all(v is None or r["event"].get(k) == v for k, v in filters.items())
            ][:limit]

    def checkpoint(self):
        with self.transaction() as db:
            records = self._read(db)
            payload = {
                "schema_version": 1,
                "ledger_id": self.ledger_id,
                "count": len(records),
                "head": records[-1]["record_hash"] if records else GENESIS,
            }
            return {**payload, "signature": signature(self.key, "checkpoint-v1", payload)}

    def verify(self, checkpoint=None):
        with self.transaction() as db:
            records = self._read(db)
            if checkpoint is not None:
                check = Checkpoint.model_validate(checkpoint)
                payload = check.model_dump(exclude={"signature"})
                if check.ledger_id != self.ledger_id or not hmac.compare_digest(
                    check.signature, signature(self.key, "checkpoint-v1", payload)
                ):
                    raise IntegrityError("Checkpoint authentication failed")
                if (
                    check.count > len(records)
                    or (records[check.count - 1]["record_hash"] if check.count else GENESIS)
                    != check.head
                ):
                    raise IntegrityError("Ledger does not contain the checkpoint prefix")
            return {
                "ledger_id": self.ledger_id,
                "count": len(records),
                "head": records[-1]["record_hash"] if records else GENESIS,
                "checkpoint_verified": checkpoint is not None,
            }

    def lineage(self, entity_id, version):
        target = Entity(id=entity_id, version=version).identity
        with self.transaction() as db:
            records = self._read(db)
            nodes, producers, edges = graph([Event.model_validate(r["event"]) for r in records])
        if target not in nodes:
            raise AuditError("Unknown lineage target")
        parents = defaultdict(list)
        for source, output, event_id in edges:
            parents[output].append((source, event_id))
        visited, found_edges, pending = set(), set(), [target]
        while pending:
            node = pending.pop()
            if node in visited:
                continue
            visited.add(node)
            for source, event_id in parents[node]:
                found_edges.add((source, node, event_id))
                pending.append(source)
        return {
            "nodes": [
                {**nodes[n].model_dump(), "external": n not in producers} for n in sorted(visited)
            ],
            "edges": [
                {"from": nodes[s].model_dump(), "to": nodes[t].model_dump(), "event_id": e}
                for s, t, e in sorted(found_edges)
            ],
        }

    def import_iam(self, rows, instance):
        from platform_audit.iam import convert

        events = convert(rows, instance)
        with self.transaction(write=True) as db:
            records = self._read(db)
            prefix = f"iam75:{instance}:"
            prior_ids = [
                int(r["event"]["event_id"].removeprefix(prefix))
                for r in records
                if r["event"]["event_id"].startswith(prefix)
            ]
            head = max(prior_ids, default=0)
            first = rows[0]["id"]
            if first > head + 1:
                raise AuditError("Missing IAM source events before this batch")
            receipts = self._append(db, events, importer=True)
            return {"receipts": receipts, "source_after": max(head, rows[-1]["id"])}
