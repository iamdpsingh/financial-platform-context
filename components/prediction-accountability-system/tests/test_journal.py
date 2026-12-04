import os
import sqlite3
from datetime import UTC, datetime

import pytest

from platform_accountability.journal import Journal


def test_atomic_immutable_restart_and_time(tmp_path):
    def clock():
        return datetime(2026, 1, 3, tzinfo=UTC)

    journal = Journal(tmp_path / "private", 66, clock)
    r = {"id": "a", "available_at": "2026-01-01T00:00:00Z", "payload": {"v": 1}}
    first = journal.append([r])[0]
    assert (
        journal.append([r])[0]["duplicate"]
        and first["captured_at"] == "2026-01-03T00:00:00.000000Z"
    )
    assert not journal.known("2026-01-02T00:00:00Z")
    assert Journal(tmp_path / "private", 66, clock).known("2026-01-04T00:00:00Z")[0]["payload"] == {
        "v": 1
    }
    with pytest.raises(ValueError):
        journal.append([{**r, "id": "new"}, {**r, "payload": {"v": 2}}])
    assert len(journal.known("2026-01-04T00:00:00Z")) == 1
    for bad in [
        {**r, "available_at": "2030-01-01T00:00:00Z"},
        {**r, "payload": {"raw": "x" * 65536}},
    ]:
        with pytest.raises(ValueError):
            journal.append([bad])
    with pytest.raises(ValueError):
        Journal(tmp_path / "private", 999)
    with sqlite3.connect(journal.path) as db:
        db.execute("UPDATE records SET body='{}'")
        db.commit()
    with pytest.raises(ValueError):
        journal.known("2026-01-04T00:00:00Z")
    os.chmod(journal.path, 0o644)
    with pytest.raises(ValueError):
        journal.known("2026-01-04T00:00:00Z")
    with pytest.raises(ValueError):
        Journal(tmp_path / "private", 66)


def test_private_storage_and_bounded_query(tmp_path):
    public = tmp_path / "public"
    public.mkdir(mode=0o755)
    with pytest.raises(ValueError):
        Journal(public, 66)
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    (private / "journal.db").symlink_to(public / "missing")
    with pytest.raises(ValueError):
        Journal(private, 66)
    journal = Journal(tmp_path / "bounded", 66)
    with sqlite3.connect(journal.path) as db:
        db.executemany(
            "INSERT INTO records(id,available,captured,body,sha) VALUES(?,?,?,?,?)",
            [(str(i), "2026", "2026", "{}", "x") for i in range(10001)],
        )
        db.commit()
    with pytest.raises(ValueError):
        journal.known("2099-01-01T00:00:00Z")
