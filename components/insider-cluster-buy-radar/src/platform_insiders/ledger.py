"""Immutable local disclosure ledger; host/filesystem owner is trusted."""

import os
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from .common import canonical, day, digest, obj, stamp, text


def xml(raw):
    if not isinstance(raw, str) or len(raw.encode()) > 5 * 1024 * 1024:
        raise ValueError("XML size limit")
    try:
        tree = ElementTree.fromstring(raw, forbid_dtd=True)
    except (ElementTree.ParseError, DefusedXmlException) as exc:
        raise ValueError("Unsafe or malformed XML") from exc
    if sum(1 for _ in tree.iter()) > 50000:
        raise ValueError("XML element limit")
    return tree


def local(tag):
    return tag.rsplit("}", 1)[-1]


def value(element, name, required=True):
    matches = [n for n in element.iter() if local(n.tag) == name]
    result = "".join(matches[0].itertext()).strip() if matches else ""
    if required and not result:
        raise ValueError("Missing XML field")
    return result


class Ledger:
    def __init__(self, root, component):
        self.root = Path(root)
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.root.is_symlink() or self.root.stat().st_mode & 0o077:
            raise ValueError("Private root required")
        self.path = self.root / "disclosures.db"
        if self.path.is_symlink():
            raise ValueError("Symlink database rejected")
        if not self.path.exists():
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            os.close(fd)
        if self.path.stat().st_mode & 0o077:
            raise ValueError("Private database required")
        with closing(sqlite3.connect(self.path)) as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, component):
                raise ValueError("Wrong component database")
            db.execute(
                "CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY,entity TEXT,period TEXT,available TEXT,captured TEXT,amends TEXT,mode TEXT,body TEXT,sha TEXT)"
            )
            db.execute(f"PRAGMA user_version={int(component)}")
            db.commit()

    def ingest(self, meta, content):
        obj(
            meta,
            ["accession", "entity", "period", "available_at", "source_url"],
            ["amends", "mode"],
        )
        accession = text(meta["accession"])
        entity = text(meta["entity"])
        period = day(meta["period"]).isoformat()
        text(meta["source_url"], 2048)
        available = stamp(meta["available_at"])
        captured = stamp(datetime.now(UTC).isoformat())
        if available > captured:
            raise ValueError("Future disclosure unavailable")
        mode = meta.get("mode", "original")
        parent = meta.get("amends")
        if mode not in {"original", "replace", "add"} or (mode == "original") != (parent is None):
            raise ValueError("Explicit amendment parent/mode required")
        body = canonical({"meta": meta, "content": content})
        sha = digest(body.encode())
        if self.path.is_symlink() or self.path.stat().st_mode & 0o077:
            raise ValueError("Database permissions changed")
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute(
                "SELECT sha,captured FROM documents WHERE id=?", (accession,)
            ).fetchone()
            if old:
                if old[0] != sha:
                    raise ValueError("Conflicting accession")
                return {
                    "accession": accession,
                    "sha256": sha,
                    "captured_at": old[1],
                    "duplicate": True,
                }
            if parent:
                previous = db.execute(
                    "SELECT entity,period,available FROM documents WHERE id=?", (parent,)
                ).fetchone()
                if not previous or previous[:2] != (entity, period) or previous[2] >= available:
                    raise ValueError("Invalid amendment chain")
                if db.execute("SELECT 1 FROM documents WHERE amends=?", (parent,)).fetchone():
                    raise ValueError("Branched amendment rejected")
            db.execute(
                "INSERT INTO documents VALUES(?,?,?,?,?,?,?,?,?)",
                (accession, entity, period, available, captured, parent, mode, body, sha),
            )
            db.commit()
        return {"accession": accession, "sha256": sha, "captured_at": captured, "duplicate": False}

    def known(self, known_at):
        cutoff = stamp(known_at)
        if self.path.is_symlink() or self.path.stat().st_mode & 0o077:
            raise ValueError("Database permissions changed")
        with closing(sqlite3.connect(self.path)) as db:
            records = db.execute(
                "SELECT id,available,captured,amends,mode,body,sha FROM documents WHERE available<=? AND captured<=? ORDER BY available,id",
                (cutoff, cutoff),
            ).fetchall()
        import json

        result = []
        for accession, available, captured, parent, mode, body, sha in records:
            if digest(body.encode()) != sha:
                raise ValueError("Disclosure checksum failed")
            parsed = json.loads(body)
            root = next(
                (r.get("root", r["accession"]) for r in result if r["accession"] == parent),
                parent or accession,
            )
            if parent and mode == "replace":
                result = [r for r in result if r.get("root") != root]
            result.append(
                dict(
                    **parsed,
                    accession=accession,
                    available_at=available,
                    captured_at=captured,
                    sha256=sha,
                    root=root,
                )
            )
        return result
