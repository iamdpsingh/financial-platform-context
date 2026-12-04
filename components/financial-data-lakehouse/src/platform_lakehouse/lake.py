"""Immutable Parquet snapshots with transactional manifests and additive payload schemas."""

import json
import os
import re
import secrets
from collections import defaultdict
from contextlib import closing
from pathlib import Path

import duckdb

from .common import ComponentError, Database, canonical, now, sha
from .contract import Record

SCHEMA = """
CREATE TABLE snapshots(dataset TEXT,version INTEGER,manifest TEXT,digest TEXT,PRIMARY KEY(dataset,version));
CREATE TABLE identities(dataset TEXT,id TEXT,PRIMARY KEY(dataset,id));
"""


def field_types(records):
    fields = {}
    for record in records:
        for key, value in record.payload.items():
            kind = (
                "null"
                if value is None
                else "boolean"
                if isinstance(value, bool)
                else "integer"
                if isinstance(value, int)
                else "number"
                if isinstance(value, float)
                else "string"
                if isinstance(value, str)
                else "object"
                if isinstance(value, dict)
                else "array"
            )
            if key in fields and fields[key] not in {kind, "null"} and kind != "null":
                raise ComponentError("Payload field changes type within batch")
            if kind != "null" or key not in fields:
                fields[key] = kind
    return fields


class Lakehouse:
    def __init__(self, root=".local/lakehouse"):
        self.root = Path(root)
        self.db = Database(self.root / "catalog.db", 70, SCHEMA)
        for folder in ["data", "staging"]:
            (self.root / folder).mkdir(mode=0o700, exist_ok=True)

    def _manifest(self, db, dataset, version=None):
        row = db.execute(
            "SELECT manifest,digest FROM snapshots WHERE dataset=? AND (? IS NULL OR version=?) ORDER BY version DESC LIMIT 1",
            (dataset, version, version),
        ).fetchone()
        if not row:
            raise ComponentError("Snapshot not found")
        manifest = json.loads(row[0])
        if sha(manifest) != row[1] or manifest["dataset"] != dataset:
            raise ComponentError("Manifest integrity failure")
        for info in manifest["files"]:
            path = self.root / info["path"]
            if (
                not path.resolve().is_relative_to((self.root / "data").resolve())
                or path.is_symlink()
                or sha(path.read_bytes()) != info["sha256"]
            ):
                raise ComponentError("Parquet integrity failure")
        return manifest

    def _file(self, records, source, day):
        stage = self.root / "staging" / (secrets.token_hex(16) + ".parquet")
        with closing(duckdb.connect(config={"threads": 2, "memory_limit": "256MB"})) as db:
            db.execute(
                "CREATE TABLE batch(record_id VARCHAR, source VARCHAR, source_record_id VARCHAR, event_time TIMESTAMPTZ, available_at TIMESTAMPTZ, ingested_at TIMESTAMPTZ, payload JSON, envelope JSON)"
            )
            db.executemany(
                "INSERT INTO batch VALUES (?,?,?,?,?,?,?,?)",
                [
                    (
                        r.record_id,
                        r.source,
                        r.source_record_id,
                        r.event_time,
                        r.available_at,
                        r.ingested_at,
                        canonical(r.payload),
                        canonical(r.model_dump()),
                    )
                    for r in records
                ],
            )
            db.execute("COPY batch TO ? (FORMAT PARQUET, COMPRESSION ZSTD)", [str(stage)])
        stage.chmod(0o600)
        with stage.open("rb") as handle:
            os.fsync(handle.fileno())
        digest = sha(stage.read_bytes())
        parent = self.root / "data" / source / day
        parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        path = parent / (digest + ".parquet")
        if path.exists():
            if path.is_symlink() or sha(path.read_bytes()) != digest:
                raise ComponentError("Existing object integrity failure")
            stage.unlink()
        else:
            stage.rename(path)
        return {"path": str(path.relative_to(self.root)), "sha256": digest, "rows": len(records)}

    def commit(self, dataset, records, *, compact=False):
        if (
            not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", dataset)
            or not isinstance(records, list)
            or (not records and not compact)
            or len(records) > 10_000
        ):
            raise ComponentError("Invalid bounded dataset commit")
        records = [Record.model_validate(r) for r in records]
        unique = {}
        for row in records:
            unique.setdefault(row.record_id, row)
        with self.db.transaction() as db:
            exists = db.execute("SELECT 1 FROM snapshots WHERE dataset=?", (dataset,)).fetchone()
            previous = self._manifest(db, dataset) if exists else None
            schema = dict(previous["payload_schema"]) if previous else {}
            for key, kind in field_types(records).items():
                if key in schema and schema[key] not in {kind, "null"} and kind != "null":
                    raise ComponentError("Breaking payload schema change")
                if kind != "null" or key not in schema:
                    schema[key] = kind
            fresh = [
                r
                for r in unique.values()
                if not db.execute(
                    "SELECT 1 FROM identities WHERE dataset=? AND id=?", (dataset, r.record_id)
                ).fetchone()
            ]
            if not fresh and not compact:
                return {"version": previous["version"], "inserted": 0, "rows": previous["rows"]}
            if not compact and len(fresh) + (previous["rows"] if previous else 0) > 10_000:
                raise ComponentError("Dataset exceeds local 10000-row limit")
            if compact:
                if not previous:
                    raise ComponentError("Cannot compact missing dataset")
                if previous["rows"] > 10_000:
                    raise ComponentError("Compaction exceeds local row limit")
                fresh = [Record.model_validate(r) for r in self._read(previous)]
                if len(fresh) != previous["rows"]:
                    raise ComponentError("Snapshot row count mismatch")
            groups = defaultdict(list)
            for row in fresh:
                groups[(row.source, row.event_time[:10])].append(row)
            files = [] if compact or not previous else list(previous["files"])
            files += [
                self._file(group, source, day) for (source, day), group in sorted(groups.items())
            ]
            manifest = {
                "dataset": dataset,
                "version": previous["version"] + 1 if previous else 1,
                "created_at": now(),
                "files": files,
                "payload_schema": schema,
                "rows": sum(f["rows"] for f in files),
                "operation": "compact" if compact else "append",
            }
            db.execute(
                "INSERT INTO snapshots VALUES (?,?,?,?)",
                (dataset, manifest["version"], canonical(manifest), sha(manifest)),
            )
            db.executemany(
                "INSERT OR IGNORE INTO identities VALUES (?,?)",
                [(dataset, r.record_id) for r in fresh],
            )
            return {
                "version": manifest["version"],
                "inserted": 0 if compact else len(fresh),
                "rows": manifest["rows"],
            }

    def _read(self, manifest, *, source=None, limit=10_000):
        files = [str(self.root / f["path"]) for f in manifest["files"]]
        if not files:
            return []
        with closing(duckdb.connect(config={"threads": 2, "memory_limit": "256MB"})) as db:
            rows = db.execute(
                "SELECT envelope FROM read_parquet(?,hive_partitioning=false) WHERE (? IS NULL OR source=?) ORDER BY event_time,record_id LIMIT ?",
                [files, source, source, limit],
            ).fetchall()
        return [Record.model_validate_json(row[0]).model_dump() for row in rows]

    def query(self, dataset, *, version=None, source=None, limit=1000):
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10_000:
            raise ComponentError("Invalid query limit")
        with self.db.transaction() as db:
            manifest = self._manifest(db, dataset, version)
            return self._read(manifest, source=source, limit=limit)

    def compact(self, dataset):
        with self.db.transaction() as db:
            manifest = self._manifest(db, dataset)
            if manifest["rows"] > 10_000:
                raise ComponentError("Compaction exceeds local row limit")
        return self.commit(dataset, [], compact=True)

    def snapshots(self, dataset):
        with self.db.transaction() as db:
            return [
                self._manifest(db, dataset, row[0])
                for row in db.execute(
                    "SELECT version FROM snapshots WHERE dataset=? ORDER BY version", (dataset,)
                ).fetchall()
            ]

    def orphans(self):
        with self.db.transaction() as db:
            live = {
                f["path"]
                for r in db.execute("SELECT manifest FROM snapshots")
                for f in json.loads(r[0])["files"]
            }
        return sorted(
            str(p.relative_to(self.root))
            for p in (self.root / "data").rglob("*.parquet")
            if str(p.relative_to(self.root)) not in live
        )
