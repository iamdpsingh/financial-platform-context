import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import pytest
from conftest import event
from pydantic import ValidationError

from platform_audit.ledger import AuditError, IntegrityError, Ledger
from platform_audit.models import GENESIS, canonical


def mutate(ledger, sql, values=()):
    with ledger.transaction(write=True) as db:
        db.execute(sql, values)


def test_append_verify_and_restart_preserve_records(ledger):
    first = ledger.append([event()])[0]
    assert first["seq"] == 1 and not first["duplicate"]
    assert len(first["record_hash"]) == 64
    stored = ledger.records()[0]
    assert stored["previous_hash"] == GENESIS
    assert stored["event"]["actor"] == "researcher"
    assert stored["recorded_at"] != stored["event"]["occurred_at"]
    restarted = Ledger(ledger.database, ledger.key_file)
    assert restarted.records() == [stored]
    assert restarted.verify()["head"] == first["record_hash"]


def test_batch_deduplication_and_conflicting_retry(ledger):
    receipts = ledger.append([event(), event(), event("event-2")])
    assert [r["seq"] for r in receipts] == [1, 1, 2]
    assert [r["duplicate"] for r in receipts] == [False, True, False]
    assert ledger.append([event()])[0]["duplicate"]
    with pytest.raises(AuditError, match="conflicts"):
        ledger.append([event("new-event"), event(action="changed")])
    assert ledger.verify()["count"] == 2


def test_invalid_event_rolls_back_entire_batch(ledger):
    with pytest.raises(ValidationError):
        ledger.append([event(), {"password": "synthetic-password-never-store"}])
    assert ledger.verify()["count"] == 0
    assert b"synthetic-password-never-store" not in ledger.database.read_bytes()


@pytest.mark.parametrize(
    "sql,values",
    [
        ("UPDATE events SET record_hash=? WHERE seq=1", ("0" * 64,)),
        ("UPDATE events SET previous_hash=? WHERE seq=2", ("0" * 64,)),
        ("UPDATE events SET event_id='forged' WHERE seq=1", ()),
        ("UPDATE events SET recorded_at='2026-12-04T00:00:00+00:00' WHERE seq=1", ()),
        ("UPDATE events SET recorded_at='2026-12-04T00:00:00' WHERE seq=1", ()),
        ("UPDATE events SET event_json='not-json' WHERE seq=1", ()),
        ("UPDATE events SET seq=10 WHERE seq=1", ()),
        ("DELETE FROM events WHERE seq=1", ()),
    ],
)
def test_tampering_blocks_read_append_verify_and_restart(ledger, sql, values):
    ledger.append([event(), event("event-2")])
    mutate(ledger, sql, values)
    for operation in [
        ledger.records,
        ledger.verify,
        lambda: ledger.append([event("new")]),
        lambda: Ledger(ledger.database, ledger.key_file),
    ]:
        with pytest.raises(IntegrityError):
            operation()


def test_valid_json_fact_edits_are_authenticated(ledger):
    ledger.append([event()])
    with ledger.transaction(write=True) as db:
        body = json.loads(db.execute("SELECT event_json FROM events").fetchone()[0])
        body["actor"] = "forged-actor"
        db.execute("UPDATE events SET event_json=?", (canonical(body),))
    with pytest.raises(IntegrityError, match="authentication"):
        ledger.verify()


def test_noncanonical_envelope_rejected(ledger):
    ledger.append([event()])
    with ledger.transaction(write=True) as db:
        body = json.loads(db.execute("SELECT event_json FROM events").fetchone()[0])
        db.execute("UPDATE events SET event_json=?", (json.dumps(body, indent=2),))
    with pytest.raises(IntegrityError, match="envelope"):
        ledger.verify()


def test_checkpoint_detects_tail_deletion_and_accepts_append_only_growth(ledger):
    empty = ledger.checkpoint()
    assert ledger.verify(empty)["checkpoint_verified"]
    ledger.append([event(), event("event-2")])
    checkpoint = ledger.checkpoint()
    ledger.append([event("event-3")])
    assert ledger.verify(checkpoint)["count"] == 3
    mutate(ledger, "DELETE FROM events WHERE seq>=2")
    # Tail removal is inherently invisible to an unanchored chain verifier.
    assert ledger.verify()["count"] == 1
    with pytest.raises(IntegrityError, match="prefix"):
        ledger.verify(checkpoint)


@pytest.mark.parametrize(
    "field,value",
    [("signature", "0" * 64), ("count", 9), ("head", "f" * 64), ("ledger_id", "a" * 32)],
)
def test_checkpoint_modifications_are_rejected(ledger, field, value):
    checkpoint = ledger.checkpoint()
    checkpoint[field] = value
    with pytest.raises(IntegrityError, match="authentication"):
        ledger.verify(checkpoint)


def test_checkpoint_from_another_ledger_rejected(ledger, tmp_path):
    other = Ledger.initialize(tmp_path / "other.db", tmp_path / "other.key")
    with pytest.raises(IntegrityError):
        other.verify(ledger.checkpoint())


def test_wrong_key_and_metadata_rejected(ledger, tmp_path):
    other = Ledger.initialize(tmp_path / "other.db", tmp_path / "other.key")
    with pytest.raises(IntegrityError):
        Ledger(ledger.database, other.key_file)
    mutate(ledger, "UPDATE metadata SET value='2' WHERE name='schema_version'")
    with pytest.raises(IntegrityError):
        ledger.verify()


def test_replaced_ledger_identity_rejected(ledger):
    mutate(ledger, "UPDATE metadata SET value=? WHERE name='ledger_id'", ("a" * 32,))
    with pytest.raises(IntegrityError):
        ledger.verify()


def test_private_permissions_symlinks_and_missing_key(ledger):
    ledger.key_file.chmod(0o644)
    with pytest.raises(AuditError):
        Ledger(ledger.database, ledger.key_file)
    ledger.key_file.chmod(0o600)
    original = ledger.key_file.with_name("original.key")
    ledger.key_file.rename(original)
    ledger.key_file.symlink_to(original)
    with pytest.raises(AuditError):
        Ledger(ledger.database, ledger.key_file)
    ledger.key_file.unlink()
    with pytest.raises(AuditError):
        Ledger(ledger.database, ledger.key_file)


def test_initialization_refuses_replacement_or_same_path(ledger, tmp_path):
    for db, key in [(ledger.database, ledger.key_file), (tmp_path / "same", tmp_path / "same")]:
        with pytest.raises(AuditError):
            Ledger.initialize(db, key)


def test_invalid_key_length(ledger):
    ledger.key_file.write_bytes(b"short")
    with pytest.raises(AuditError, match="key"):
        Ledger(ledger.database, ledger.key_file)


def test_shared_directory_rejected(tmp_path):
    data = tmp_path / "shared"
    data.mkdir(mode=0o755)
    with pytest.raises(AuditError, match="directory"):
        Ledger.initialize(data / "a.db", data / "a.key")


def test_mutated_database_permissions_rejected(ledger):
    ledger.database.chmod(0o644)
    with pytest.raises(AuditError):
        ledger.verify()


def test_naive_recorder_clock_rejected_without_partial_write(ledger):
    ledger.clock = lambda: datetime(2026, 12, 3)
    with pytest.raises(AuditError, match="clock"):
        ledger.append([event()])
    assert ledger.verify()["count"] == 0


def test_concurrent_writers_serialize_without_lost_or_duplicate_sequences(ledger):
    def write(i):
        return Ledger(ledger.database, ledger.key_file).append([event(f"concurrent-{i}")])[0]["seq"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        sequences = list(pool.map(write, range(20)))
    assert sorted(sequences) == list(range(1, 21))
    assert ledger.verify()["count"] == 20


def test_query_pagination_and_decision_history(ledger):
    ledger.append(
        [
            event(
                "d1",
                kind="decision",
                decision="proposed",
                rationale="Synthetic proposal",
                correlation_id="run-1",
            ),
            event(
                "d2",
                kind="decision",
                decision="approved",
                rationale="Synthetic review",
                correlation_id="run-1",
            ),
            event("audit-1", component_id=75, actor="operator"),
        ]
    )
    rows = ledger.records(
        kind="decision", resource="dataset", actor="researcher", correlation_id="run-1", limit=1
    )
    assert rows[0]["event"]["decision"] == "proposed"
    second = ledger.records(kind="decision", after=rows[0]["seq"])
    assert second[0]["event"]["decision"] == "approved"
    assert len(ledger.records(component_id=75)) == 1
    assert ledger.records(actor="unknown") == []


@pytest.mark.parametrize(
    "query", [{"after": -1}, {"after": True}, {"limit": 0}, {"limit": 1001}, {"limit": True}]
)
def test_query_bounds(ledger, query):
    with pytest.raises(AuditError):
        ledger.records(**query)


@pytest.mark.parametrize("events", [[], [None] * 1001])
def test_batch_bounds(ledger, events):
    with pytest.raises(AuditError):
        ledger.append(events)


def test_reserved_import_ids_cannot_be_forged_through_generic_append(ledger):
    with pytest.raises(AuditError, match="reserved"):
        ledger.append([event("iam75:demo:1")])


def test_key_material_never_stored_in_database_or_query_output(ledger):
    ledger.append([event()])
    assert ledger.key not in ledger.database.read_bytes()
    assert ledger.key.hex() not in canonical(ledger.records())
    with ledger.transaction() as db:
        assert len(list(db.execute("SELECT * FROM events"))) == 1
