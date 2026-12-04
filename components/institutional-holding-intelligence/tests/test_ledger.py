import os
import sqlite3

import pytest

from platform_holdings.ledger import Ledger, local, value, xml

META = {
    "accession": "a",
    "entity": "1",
    "period": "2025-12-31",
    "available_at": "2026-01-01T00:00:00Z",
    "source_url": "https://example.invalid/source",
}


def test_immutable_amendments_and_knowledge(tmp_path):
    ledger = Ledger(tmp_path / "private", 19)
    ledger.ingest(META, {"v": 1})
    assert ledger.ingest(META, {"v": 1})["duplicate"]
    with pytest.raises(ValueError):
        ledger.ingest(META, {"v": 2})
    assert ledger.known("2026-01-01T00:00:00Z") == []
    assert len(ledger.known("2099-01-01T00:00:00Z")) == 1
    amendment = {
        **META,
        "accession": "b",
        "available_at": "2026-02-01T00:00:00Z",
        "amends": "a",
        "mode": "add",
    }
    ledger.ingest(amendment, {"v": 2})
    assert len(ledger.known("2099-01-01T00:00:00Z")) == 2
    ledger.ingest(
        {
            **amendment,
            "accession": "c",
            "available_at": "2026-03-01T00:00:00Z",
            "amends": "b",
            "mode": "replace",
        },
        {"v": 3},
    )
    records = Ledger(tmp_path / "private", 19).known("2099-01-01T00:00:00Z")
    assert [r["accession"] for r in records] == ["c"] and records[0]["root"] == "a"
    for meta in [
        {**amendment, "accession": "d"},
        {**amendment, "accession": "e", "amends": "missing"},
        {**META, "accession": "future", "available_at": "2099-01-01T00:00:00Z"},
        {**META, "mode": "replace"},
    ]:
        with pytest.raises(ValueError):
            ledger.ingest(meta, {})
    with pytest.raises(ValueError):
        Ledger(tmp_path / "private", 999)
    with sqlite3.connect(ledger.path) as db:
        db.execute("UPDATE documents SET body='{}'")
        db.commit()
    with pytest.raises(ValueError):
        ledger.known("2099-01-01T00:00:00Z")
    os.chmod(ledger.path, 0o644)
    with pytest.raises(ValueError):
        Ledger(tmp_path / "private", 19)
    with pytest.raises(ValueError):
        ledger.known("2099-01-01T00:00:00Z")
    with pytest.raises(ValueError):
        ledger.ingest(META, {})


def test_private_xml_guards(tmp_path):
    root = tmp_path / "public"
    root.mkdir(mode=0o755)
    with pytest.raises(ValueError):
        Ledger(root, 19)
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    (private / "disclosures.db").symlink_to(root / "x")
    with pytest.raises(ValueError):
        Ledger(private, 19)
    for raw in [
        "<bad>",
        '<!DOCTYPE x [<!ENTITY x "secret">]><x>&x;</x>',
        None,
        "x" * (5 * 1024 * 1024 + 1),
        "<x>" + "<a/>" * 50001 + "</x>",
    ]:
        with pytest.raises(ValueError):
            xml(raw)
    node = xml("<x><a>hi</a></x>")
    assert local("{urn:x}a") == "a" and value(node, "a") == "hi" and value(node, "b", False) == ""
    with pytest.raises(ValueError):
        value(node, "b")
