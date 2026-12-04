"""Tests for causal PIT panels and lookahead-leakage audits."""

import json
import subprocess
import sys

import pytest

from platform_pit.common import ComponentError, sha
from platform_pit.contract import make_record
from platform_pit.features import audit_no_leakage, build_pit_panel
from platform_pit.store import PointInTime


def _seed_store(path):
    store = PointInTime(path)
    r1 = make_record(
        "macro",
        "GDP_US",
        "2026-09-30T00:00:00Z",
        "2026-10-30T12:30:00Z",
        {"value": "28.1"},
        sha(b"v1"),
        "2026-10-30T12:31:00Z",
    ).model_dump()
    r2 = make_record(
        "macro",
        "GDP_US",
        "2026-09-30T00:00:00Z",
        "2026-11-28T12:30:00Z",
        {"value": "28.4"},
        sha(b"v2"),
        "2026-11-28T12:31:00Z",
    ).model_dump()
    store.put([r1, r2])
    return store, r1, r2


def test_pit_panel_lag_and_leakage_audit(tmp_path):
    store, r1, r2 = _seed_store(tmp_path / "pit.db")
    panel = build_pit_panel(
        store,
        source="macro",
        entity_ids=["GDP_US", "CPI_US"],
        timestamps=["2026-10-15T00:00:00Z", "2026-11-01T00:00:00Z", "2026-12-01T00:00:00Z"],
        value_field="value",
        known_lag_seconds=0,
    )
    assert panel["total_cells"] == 6
    assert panel["available_cells"] == 2
    gdp_cells = [c for c in panel["cells"] if c["entity_id"] == "GDP_US"]
    assert gdp_cells[0]["available"] is False
    assert gdp_cells[1]["value"] == "28.1"
    assert gdp_cells[2]["value"] == "28.4"

    clean = audit_no_leakage(
        store,
        observations=[{"record_id": r1["record_id"], "decision_time": "2026-11-01T00:00:00Z"}],
        strict=True,
    )
    assert clean["clean"] is True

    leaked = audit_no_leakage(
        store,
        observations=[
            {"record_id": r2["record_id"], "decision_time": "2026-11-01T00:00:00Z"},
            {"record_id": "missing", "decision_time": "2026-12-01T00:00:00Z"},
            {"decision_time": "2026-12-01T00:00:00Z"},
        ],
    )
    assert leaked["clean"] is False
    assert leaked["violation_count"] == 3
    with pytest.raises(ComponentError):
        audit_no_leakage(
            store,
            observations=[{"record_id": r2["record_id"], "decision_time": "2026-11-01T00:00:00Z"}],
            strict=True,
        )


def test_pit_panel_validation_and_cli(tmp_path):
    db_path = tmp_path / "pit_cli.db"
    store, r1, _ = _seed_store(db_path)

    with pytest.raises(ComponentError):
        build_pit_panel(
            store,
            source="macro",
            entity_ids=[],
            timestamps=["2026-11-01T00:00:00Z"],
            value_field="value",
        )
    with pytest.raises(ComponentError):
        build_pit_panel(
            store,
            source="macro",
            entity_ids=["GDP_US"],
            timestamps=["2026-11-02T00:00:00Z", "2026-11-01T00:00:00Z"],
            value_field="value",
        )
    with pytest.raises(ComponentError):
        build_pit_panel(
            store,
            source="macro",
            entity_ids=["GDP_US"],
            timestamps=["2026-11-01T00:00:00Z"],
            value_field="value",
            known_lag_seconds=-1,
        )
    with pytest.raises(ComponentError):
        audit_no_leakage(store, observations=[])

    panel_cfg = tmp_path / "panel.json"
    panel_cfg.write_text(
        json.dumps(
            {
                "source": "macro",
                "entity_ids": ["GDP_US"],
                "timestamps": ["2026-11-01T00:00:00Z"],
                "value_field": "value",
            }
        )
    )
    env = {"POINT_IN_TIME_DATABASE": str(db_path)}
    out = subprocess.run(  # noqa: S603 — fixed Python module CLI test
        [sys.executable, "-m", "platform_pit.cli", "panel", "--file", str(panel_cfg)],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(out.stdout)["available_cells"] == 1

    audit_cfg = tmp_path / "audit.json"
    audit_cfg.write_text(
        json.dumps(
            {
                "observations": [
                    {"record_id": r1["record_id"], "decision_time": "2026-11-01T00:00:00Z"}
                ]
            }
        )
    )
    a_out = subprocess.run(  # noqa: S603 — fixed Python module CLI test
        [sys.executable, "-m", "platform_pit.cli", "audit-leakage", "--file", str(audit_cfg)],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(a_out.stdout)["clean"] is True
