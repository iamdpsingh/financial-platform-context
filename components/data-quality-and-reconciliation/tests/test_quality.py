import json
from decimal import Decimal

import pytest
from test_contract import fact

from platform_quality.checks import Column, Rules, decimal, reconcile, validate
from platform_quality.cli import main
from platform_quality.common import ComponentError


def rules(**changes):
    base = {
        "columns": {
            "id": {"type": "string"},
            "amount": {"type": "decimal", "minimum": "0"},
            "currency": {"type": "string", "pattern": "^[A-Z]{3}$"},
            "event_time": {"type": "timestamp"},
            "available_at": {"type": "timestamp"},
        },
        "unique_by": ["id"],
    }
    base.update(changes)
    return base


def test_clean_dataset_duplicate_quarantine_and_empty_failure():
    good = [fact(source_id="first"), fact("0.20", source_id="second")]
    result = validate(good, rules(), as_of="2026-01-04T00:00:00Z")
    assert result["passed"] and result["accepted_count"] == 2
    duplicate = validate([good[0], good[0]], rules(), as_of="2026-01-04T00:00:00Z")
    assert duplicate["rejected_count"] == 2 and duplicate["accepted_count"] == 0
    assert not validate([], rules(), as_of="2026-01-04T00:00:00Z")["passed"]


@pytest.mark.parametrize(
    "row",
    [
        fact("-1"),
        fact(extra={"currency": "bad"}),
        fact(extra={"amount": "NaN"}),
        fact(extra={"amount": 0.1}),
        fact(extra={"unknown": "x"}),
        fact(extra={"id": None}),
        fact(event="2026-01-03T00:00:00Z"),
        {"record_id": "forged"},
    ],
)
def test_invalid_rows_are_quarantined_without_echoing_values(row):
    result = validate([row], rules(), as_of="2026-01-04T00:00:00Z")
    assert not result["passed"] and result["rejected_count"] == 1
    assert "payload" not in json.dumps(result["quarantine"])


def test_freshness_future_information_foreign_keys_and_schema_types():
    assert (
        "stale_record"
        in validate([fact()], rules(max_age_seconds=1), as_of="2026-01-04T00:00:00Z")["quarantine"][
            0
        ]["reasons"]
    )
    assert (
        "future_information"
        in validate([fact()], rules(), as_of="2026-01-02T00:00:00Z")["quarantine"][0]["reasons"]
    )
    assert not validate(
        [fact()], rules(foreign_keys={"currency": ["INR"]}), as_of="2026-01-04T00:00:00Z"
    )["passed"]
    extra = {
        "count": {"type": "integer", "maximum": "2"},
        "active": {"type": "boolean"},
        "optional": {"type": "string", "nullable": True},
    }
    config = rules()
    config["columns"].update(extra)
    assert validate(
        [fact(extra={"count": "2", "active": True})], config, as_of="2026-01-04T00:00:00Z"
    )["passed"]
    assert not validate(
        [fact(extra={"count": "3", "active": "true"})], config, as_of="2026-01-04T00:00:00Z"
    )["passed"]
    config = rules()
    config["columns"]["currency"]["allowed"] = ["INR"]
    assert not validate([fact()], config, as_of="2026-01-04T00:00:00Z")["passed"]


def test_exact_reconciliation_group_grain_and_missing_groups():
    records = [
        fact("0.10", source_id="a"),
        fact("0.20", source_id="b"),
        fact("2", source_id="c", extra={"currency": "INR"}),
    ]
    result = reconcile(
        records,
        amount="amount",
        group_by=["currency"],
        expected=[{"currency": "USD", "amount": "0.30"}, {"currency": "INR", "amount": "2"}],
    )
    assert result["passed"] and all(Decimal(g["difference"]) == 0 for g in result["groups"])
    assert not reconcile(
        records,
        amount="amount",
        group_by=["currency"],
        expected=[{"currency": "USD", "amount": "0.30"}],
    )["passed"]
    with pytest.raises(ComponentError):
        reconcile(
            records, amount="amount", group_by=["id"], expected=[{"id": "a", "amount": "0.1"}]
        )
    with pytest.raises(ComponentError):
        reconcile(records, amount="amount", group_by=["currency"], expected=[])
    with pytest.raises(ComponentError):
        reconcile(
            records,
            amount="amount",
            group_by=["currency"],
            expected=[{"currency": "USD", "amount": "1"}, {"currency": "USD", "amount": "2"}],
        )


def test_high_precision_total_does_not_use_default_decimal_context():
    result = reconcile(
        [
            fact("12345678901234567890.123456789012345678", source_id="a"),
            fact("0.000000000000000001", source_id="b"),
        ],
        amount="amount",
        group_by=["currency"],
        expected=[{"currency": "USD", "amount": "12345678901234567890.123456789012345679"}],
    )
    assert result["passed"]


@pytest.mark.parametrize(
    "value", [float("nan"), 0.1, True, "Infinity", "1e100", "0.0000000000000000001"]
)
def test_nonexact_or_unbounded_decimals_rejected(value):
    with pytest.raises(ValueError):
        decimal(value)


@pytest.mark.parametrize(
    "config",
    [{"type": "string", "pattern": "(a+)+$"}, {"type": "decimal", "minimum": "2", "maximum": "1"}],
)
def test_unsafe_rules_rejected(config):
    with pytest.raises(ValueError):
        Column(**config)
    with pytest.raises(ValueError):
        Rules(columns={}, unique_by=["missing"])


def test_cli_gate_exit_codes_and_error_redaction(tmp_path, monkeypatch, capsys):
    rows = tmp_path / "records.json"
    rows.write_text(json.dumps([fact()]))
    rule_file = tmp_path / "rules.json"
    rule_file.write_text(json.dumps(rules()))
    args = [
        "data-quality-and-reconciliation",
        "validate",
        "--records",
        str(rows),
        "--rules",
        str(rule_file),
        "--as-of",
        "2026-01-04T00:00:00Z",
    ]
    monkeypatch.setattr("sys.argv", args)
    main()
    assert json.loads(capsys.readouterr().out)["passed"]
    rows.write_text("[]")
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 1
    capsys.readouterr()
    rule_file.write_text('{"password":"never-print"}')
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 2 and "never-print" not in capsys.readouterr().err
