import hashlib

import pytest
from conftest import event, source_row
from pydantic import ValidationError

from platform_audit.iam import convert
from platform_audit.ledger import AuditError
from platform_audit.models import Entity, canonical


def ref(name, version="v1", sha256=None):
    return Entity(id=name, version=version, sha256=sha256)


def test_lineage_reconstructs_versioned_ancestors_and_external_roots(ledger):
    ledger.append(
        [
            event(
                "derive-clean",
                kind="lineage",
                inputs=[ref("raw", sha256="a" * 64)],
                outputs=[ref("clean")],
            ),
            event(
                "derive-model",
                kind="lineage",
                inputs=[ref("clean"), ref("labels")],
                outputs=[ref("model")],
            ),
            event(
                "other-version", kind="research", outputs=[ref("model", "v2")], code_commit="b" * 40
            ),
        ]
    )
    lineage = ledger.lineage("model", "v1")
    assert {n["id"] for n in lineage["nodes"]} == {"raw", "clean", "labels", "model"}
    assert len(lineage["edges"]) == 3
    assert {n["id"] for n in lineage["nodes"] if n["external"]} == {"raw", "labels"}
    assert {e["event_id"] for e in lineage["edges"]} == {"derive-clean", "derive-model"}
    assert len(ledger.lineage("model", "v2")["nodes"]) == 1
    with pytest.raises(AuditError, match="Unknown"):
        ledger.lineage("missing", "v1")


def test_duplicate_producer_cycle_and_digest_conflict_roll_back(ledger):
    ledger.append(
        [
            event(
                "first",
                kind="lineage",
                inputs=[ref("raw", sha256="a" * 64)],
                outputs=[ref("clean")],
            )
        ]
    )
    invalid = [
        event("duplicate", kind="research", outputs=[ref("clean")]),
        event("cycle", kind="lineage", inputs=[ref("clean")], outputs=[ref("raw")]),
        event(
            "digest-conflict",
            kind="lineage",
            inputs=[ref("raw", sha256="b" * 64)],
            outputs=[ref("other")],
        ),
    ]
    for record in invalid:
        with pytest.raises(AuditError):
            ledger.append([record])
        assert ledger.verify()["count"] == 1


def test_batched_graph_errors_are_atomic(ledger):
    with pytest.raises(AuditError, match="cycle"):
        ledger.append(
            [
                event("a", kind="lineage", inputs=[ref("first")], outputs=[ref("second")]),
                event("b", kind="lineage", inputs=[ref("second")], outputs=[ref("first")]),
            ]
        )
    assert ledger.records() == []


@pytest.mark.parametrize(
    "changes",
    [
        {"occurred_at": "2026-12-03T10:00:00"},
        {"component_id": True},
        {"component_id": 79},
        {"actor": "name\nforged-log-line"},
        {"event_id": ""},
        {"kind": "decision"},
        {"kind": "audit", "decision": "approved"},
        {"kind": "lineage"},
        {"inputs": [ref("same"), ref("same")]},
        {"outputs": [ref("same"), ref("same")]},
        {"inputs": [ref("same")], "outputs": [ref("same")]},
        {"password": "synthetic-do-not-store"},
        {"rationale": "x" * 2049},
    ],
)
def test_schema_constraints(changes):
    with pytest.raises(ValidationError):
        event(**changes)


def test_import_preserves_source_facts_and_digest_and_retries(ledger):
    rows = [
        source_row(1),
        source_row(2, actor=None, outcome="denied"),
        source_row(3, outcome="throttled"),
    ]
    result = ledger.import_iam(rows, "demo")
    assert result["source_after"] == 3
    assert not any(r["duplicate"] for r in result["receipts"])
    stored = ledger.records(component_id=75)
    assert stored[0]["event"]["resource"] == "*"
    assert (
        stored[0]["event"]["source_digest"]
        == hashlib.sha256(canonical(rows[0]).encode()).hexdigest()
    )
    assert stored[1]["event"]["actor"] == "unknown"
    assert stored[2]["event"]["outcome"] == "throttled"
    assert all(r["duplicate"] for r in ledger.import_iam(rows, "demo")["receipts"])
    assert ledger.import_iam([source_row(4)], "demo")["source_after"] == 4
    assert ledger.verify()["count"] == 4


def test_import_source_gaps_and_conflicts_are_rejected(ledger):
    with pytest.raises(AuditError, match="Missing"):
        ledger.import_iam([source_row(2)], "demo")
    ledger.import_iam([source_row()], "demo")
    with pytest.raises(AuditError, match="Missing"):
        ledger.import_iam([source_row(3)], "demo")
    with pytest.raises(AuditError, match="conflicts"):
        ledger.import_iam([source_row(action="forged")], "demo")
    assert ledger.verify()["count"] == 1


def test_source_instances_are_distinct(ledger):
    ledger.import_iam([source_row()], "first")
    ledger.import_iam([source_row()], "second")
    assert ledger.verify()["count"] == 2


@pytest.mark.parametrize(
    "rows,instance",
    [
        ([], "demo"),
        ([source_row()] * 1001, "demo"),
        ([source_row(), source_row(3)], "demo"),
        ([source_row(2), source_row(1)], "demo"),
        ([source_row(), source_row()], "demo"),
        ([source_row(outcome="unknown")], "demo"),
        ([source_row(occurred=float("nan"))], "demo"),
        ([source_row(occurred=1e30)], "demo"),
        ([source_row(id=True)], "demo"),
        ([{**source_row(), "password": "never-store"}], "demo"),
        ([source_row()], "bad:instance"),
        ([source_row()], "bad/instance"),
        ([source_row()], "x" * 49),
    ],
)
def test_import_invalid_or_missing_source_information(rows, instance):
    with pytest.raises((AuditError, ValidationError)):
        convert(rows, instance)


def test_import_detects_changed_timestamp_below_output_precision(ledger):
    ledger.import_iam([source_row(occurred=0.0000001)], "demo")
    with pytest.raises(AuditError, match="conflicts"):
        ledger.import_iam([source_row(occurred=0.0000002)], "demo")
