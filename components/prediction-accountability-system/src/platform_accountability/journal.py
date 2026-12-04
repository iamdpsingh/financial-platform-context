"""Atomic immutable source journal on a trusted local host; no encryption/remote attestation."""

import json
import os
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from .common import canonical, digest, obj, rows, stamp, text


class Journal:
    def __init__(self, root, component, clock=None):
        self.clock = clock or (lambda: datetime.now(UTC))
        self.root = Path(root)
        self.root.mkdir(parents=True, mode=0o700, exist_ok=True)
        if self.root.is_symlink() or self.root.stat().st_mode & 0o077:
            raise ValueError("Private journal root required")
        self.path = self.root / "journal.db"
        self.component = component
        if self.path.is_symlink():
            raise ValueError("Symlink journal rejected")
        if not self.path.exists():
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            os.close(fd)
        self.private()
        with closing(sqlite3.connect(self.path)) as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, component):
                raise ValueError("Incompatible component journal")
            db.execute(
                "CREATE TABLE IF NOT EXISTS records(seq INTEGER PRIMARY KEY,id TEXT UNIQUE,available TEXT,captured TEXT,body TEXT,sha TEXT)"
            )
            db.execute(f"PRAGMA user_version={int(component)}")
            db.commit()

    def private(self):
        if self.path.is_symlink() or self.path.stat().st_mode & 0o077:
            raise ValueError("Journal permissions changed")

    def append(self, records, deadline=None):
        prepared = []
        captured = stamp(self.clock().isoformat())
        for record in rows(records, maximum=1000):
            obj(record, ["id", "available_at", "payload"])
            identity = text(record["id"])
            available = stamp(record["available_at"])
            body = canonical(record)
            if available > captured or len(body.encode()) > 65536:
                raise ValueError("Future/oversized source record")
            prepared.append((identity, available, captured, body, digest(body.encode())))
        self.private()
        result = []
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            db.execute("BEGIN IMMEDIATE")
            committed_capture = stamp(self.clock().isoformat())
            if deadline is not None and committed_capture >= stamp(deadline):
                raise ValueError("Registration target reached before lock acquisition")
            for identity, available, captured, body, sha in prepared:
                captured = committed_capture
                previous = db.execute(
                    "SELECT captured,sha FROM records WHERE id=?", (identity,)
                ).fetchone()
                if previous:
                    if previous[1] != sha:
                        raise ValueError("Immutable record conflict")
                    result.append(
                        {
                            "id": identity,
                            "captured_at": previous[0],
                            "sha256": sha,
                            "duplicate": True,
                        }
                    )
                    continue
                db.execute(
                    "INSERT INTO records(id,available,captured,body,sha) VALUES(?,?,?,?,?)",
                    (identity, available, captured, body, sha),
                )
                result.append(
                    {"id": identity, "captured_at": captured, "sha256": sha, "duplicate": False}
                )
            db.commit()
        return result

    def known(self, known_at):
        self.private()
        cutoff = stamp(known_at)
        with closing(sqlite3.connect(self.path)) as db:
            records = db.execute(
                "SELECT body,sha,captured FROM records WHERE available<=? AND captured<=? ORDER BY seq LIMIT 10001",
                (cutoff, cutoff),
            ).fetchall()
        if len(records) > 10000:
            raise ValueError("Explicit query bound exceeded")
        result = []
        for body, sha, captured in records:
            if digest(body.encode()) != sha:
                raise ValueError("Journal checksum failure")
            result.append({**json.loads(body), "captured_at": captured, "sha256": sha})
        return result
