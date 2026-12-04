"""Immutable source capture, resumable normalization, quarantine, and conditional fetch."""

import csv
import io
import json
import os
import tempfile
import time
from itertools import islice
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from pydantic import BaseModel, ConfigDict, model_validator

from .common import ComponentError, Database, canonical, now, sha, stamp
from .contract import Name, make_record

MAX_BYTES = 10 * 1024 * 1024
SCHEMA = """
CREATE TABLE snapshots(source TEXT,version TEXT,mapping TEXT,cursor INTEGER,total INTEGER,PRIMARY KEY(source,version,mapping));
CREATE TABLE records(id TEXT PRIMARY KEY,body TEXT);
CREATE TABLE quarantine(source TEXT,version TEXT,mapping TEXT,line INTEGER,reason TEXT,raw_hash TEXT,PRIMARY KEY(source,version,mapping,line));
CREATE TABLE fetches(url_hash TEXT PRIMARY KEY,etag TEXT,modified TEXT,version TEXT);
"""


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    format: str = "ndjson"
    id_field: str = "id"
    event_field: str = "event_time"
    available_field: str = "available_at"
    event_time: str | None = None
    available_at: str | None = None

    @model_validator(mode="after")
    def valid(self):
        if self.format not in {"csv", "ndjson", "text"}:
            raise ValueError("Unsupported source format")
        if self.format == "text" and (self.event_time is None or self.available_at is None):
            raise ValueError("Document timestamps must be supplied explicitly")
        for value in [self.event_time, self.available_at]:
            if value is not None:
                stamp(value)
        return self


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


class Ingestor:
    def __init__(self, root=".local/ingestion", *, clock=now):
        self.root = Path(root)
        self.db = Database(self.root / "catalog.db", 68, SCHEMA)
        (self.root / "raw").mkdir(mode=0o700, exist_ok=True)
        self.clock = clock

    def blob(self, data):
        version = sha(data)
        path = self.root / "raw" / version
        if path.exists():
            if path.is_symlink() or sha(path.read_bytes()) != version:
                raise ComponentError("Raw evidence integrity failure")
        else:
            with tempfile.NamedTemporaryFile(
                dir=self.root / "raw", prefix=".capture-", delete=False
            ) as handle:
                stage = Path(handle.name)
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            stage.replace(path)
        return version

    def fetch(self, url, *, sleep=time.sleep):
        parsed = urlsplit(url)
        if (
            parsed.scheme not in {"https", "http"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.fragment
            or parsed.query
        ):
            raise ComponentError("Only credential-free public source URLs are supported")
        if parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "::1"}:
            raise ComponentError("Plain HTTP is limited to loopback")

        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None

        opener = build_opener(ProxyHandler({}), NoRedirect())
        key, headers = sha(url.encode()), {}
        with self.db.transaction() as db:
            prior = db.execute("SELECT * FROM fetches WHERE url_hash=?", (key,)).fetchone()
        if prior:
            if prior["etag"]:
                headers["If-None-Match"] = prior["etag"]
            if prior["modified"]:
                headers["If-Modified-Since"] = prior["modified"]
        for attempt in range(3):
            try:
                with opener.open(Request(url, headers=headers), timeout=3) as response:  # noqa: S310 — restricted operator-configured HTTP(S)
                    data = response.read(MAX_BYTES + 1)
                    if len(data) > MAX_BYTES:
                        raise ComponentError("Source exceeds capture limit")
                    version = self.blob(data)
                    with self.db.transaction() as db:
                        db.execute(
                            "INSERT INTO fetches VALUES (?,?,?,?) ON CONFLICT(url_hash) DO UPDATE SET etag=excluded.etag,modified=excluded.modified,version=excluded.version",
                            (
                                key,
                                response.headers.get("ETag"),
                                response.headers.get("Last-Modified"),
                                version,
                            ),
                        )
                    return data
            except HTTPError as exc:
                if exc.code == 304 and prior:
                    path = self.root / "raw" / prior["version"]
                    if path.is_symlink() or sha(path.read_bytes()) != prior["version"]:
                        raise ComponentError("Cached capture integrity failure") from exc
                    return path.read_bytes()
                if exc.code not in {429, 500, 502, 503, 504} or attempt == 2:
                    raise ComponentError("Source HTTP request failed") from exc
                retry = exc.headers.get("Retry-After", "")
                sleep(min(5, int(retry)) if retry.isdigit() else 2**attempt)
            except URLError as exc:
                if attempt == 2:
                    raise ComponentError("Source connection failed") from exc
                sleep(2**attempt)
        raise ComponentError("Source retries exhausted")

    def ingest(self, source, data, *, batch_size=100, max_batches=None):
        source = Source.model_validate(source)
        if (
            not isinstance(data, bytes)
            or len(data) > MAX_BYTES
            or not 1 <= batch_size <= 1000
            or (max_batches is not None and max_batches < 1)
        ):
            raise ComponentError("Invalid bounded ingestion request")
        version = self.blob(data)
        mapping = sha({"source": source.model_dump(), "parser_version": 1, "contract_version": 1})
        text = data.decode("utf-8")
        if source.format == "csv":
            reader = csv.DictReader(io.StringIO(text))
            if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
                raise ComponentError("Missing or duplicate CSV columns")
            rows = list(islice(reader, 50_001))
        else:
            rows = (
                [text]
                if source.format == "text"
                else [line.rstrip("\r\n") for line in islice(io.StringIO(text), 50_001)]
            )
        if len(rows) > 50_000:
            raise ComponentError("Snapshot record limit exceeded")
        with self.db.transaction() as db:
            db.execute(
                "INSERT OR IGNORE INTO snapshots VALUES (?,?,?,0,?)",
                (source.name, version, mapping, len(rows)),
            )
            cursor = db.execute(
                "SELECT cursor FROM snapshots WHERE source=? AND version=? AND mapping=?",
                (source.name, version, mapping),
            ).fetchone()[0]
        processed, inserted, bad, batches = 0, 0, 0, 0
        while cursor < len(rows) and (max_batches is None or batches < max_batches):
            end = min(cursor + batch_size, len(rows))
            with self.db.transaction() as db:
                current = db.execute(
                    "SELECT cursor FROM snapshots WHERE source=? AND version=? AND mapping=?",
                    (source.name, version, mapping),
                ).fetchone()[0]
                if current != cursor:
                    raise ComponentError("Snapshot progressed in another writer; retry")
                for offset in range(cursor, end):
                    row = rows[offset]
                    try:
                        if source.format == "ndjson":
                            payload = json.loads(
                                row, parse_float=str, object_pairs_hook=object_pairs
                            )
                        elif source.format == "text":
                            payload = {"text": row, "id": "document"}
                        else:
                            payload = row
                        if (
                            not isinstance(payload, dict)
                            or None in payload
                            or any(v is None for v in payload.values())
                        ):
                            raise ValueError("Invalid source object")
                        source_id = (
                            payload[source.id_field] if source.format != "text" else "document"
                        )
                        if type(source_id) not in (str, int):
                            raise ValueError("Invalid source identifier")
                        record = make_record(
                            source.name,
                            source_id,
                            source.event_time or payload[source.event_field],
                            source.available_at or payload[source.available_field],
                            payload,
                            version,
                            self.clock(),
                        )
                    except (ValueError, TypeError, KeyError, RecursionError):
                        db.execute(
                            "INSERT OR IGNORE INTO quarantine VALUES (?,?,?,?,?,?)",
                            (
                                source.name,
                                version,
                                mapping,
                                offset + 1,
                                "invalid_record",
                                sha(
                                    row.encode()
                                    if isinstance(row, str)
                                    else canonical(row).encode()
                                ),
                            ),
                        )
                        bad += 1
                    else:
                        inserted += db.execute(
                            "INSERT OR IGNORE INTO records VALUES (?,?)",
                            (record.record_id, canonical(record.model_dump())),
                        ).rowcount
                    processed += 1
                db.execute(
                    "UPDATE snapshots SET cursor=? WHERE source=? AND version=? AND mapping=?",
                    (end, source.name, version, mapping),
                )
            cursor, batches = end, batches + 1
        return {
            "source": source.name,
            "source_version": version,
            "mapping": mapping,
            "cursor": cursor,
            "total": len(rows),
            "complete": cursor == len(rows),
            "processed": processed,
            "inserted": inserted,
            "quarantined": bad,
        }

    def records(self):
        with self.db.transaction() as db:
            return [json.loads(r[0]) for r in db.execute("SELECT body FROM records ORDER BY id")]

    def quarantine(self):
        with self.db.transaction() as db:
            return [
                dict(r) for r in db.execute("SELECT * FROM quarantine ORDER BY source,version,line")
            ]
