import copy
from decimal import Decimal

import pytest

from platform_macro.engine import analyze


def query(**kw):
    return {"action": "as-of", "series": "SYN", "known_at": "2099-01-01T00:00:00Z", **kw}


def test_vintages_aggregation_and_actual_capture(example):
    receipt = analyze(example)["receipts"][0]
    assert analyze(example)["receipts"][0]["duplicate"]
    assert not analyze(query(known_at="2026-02-01T00:00:00Z"))["observations"]
    periods = [r["payload"]["period"] for r in example["records"]]
    r = analyze(query(aggregation="mean", expected_periods=periods))
    assert Decimal(r["aggregate"]) == 35
    assert analyze(query(aggregation="last", expected_periods=periods))["aggregate"] == "60"
    assert analyze(query(aggregation="sum", expected_periods=periods))["aggregate"] == "210"
    revision = copy.deepcopy(example["records"][0])
    revision["id"] = "revised"
    revision["available_at"] = "2026-03-01T00:00:00Z"
    revision["payload"]["value"] = "99"
    analyze({"action": "ingest", "records": [revision]})
    assert analyze(query())["observations"][0]["payload"]["value"] == "99"
    assert (
        analyze(query(known_at=receipt["captured_at"]))["observations"][0]["payload"]["value"]
        == "10"
    )


def test_missing_definitions_and_ambiguous(example):
    for field, value in [("frequency", "D"), ("seasonal_adjustment", "?"), ("period", "bad")]:
        bad = copy.deepcopy(example)
        bad["records"][0]["payload"][field] = value
        with pytest.raises(ValueError):
            analyze(bad)
    example["records"][0]["payload"]["value"] = None
    analyze(example)
    with pytest.raises(ValueError):
        analyze(
            query(
                aggregation="mean",
                expected_periods=[r["payload"]["period"] for r in example["records"]],
            )
        )
    with pytest.raises(ValueError):
        analyze(query(aggregation="bad"))
    bad = copy.deepcopy(example["records"][1])
    bad["id"] = "new"
    bad["available_at"] = "2026-04-01T00:00:00Z"
    bad["payload"]["unit"] = "different"
    analyze({"action": "ingest", "records": [bad]})
    with pytest.raises(ValueError):
        analyze(query())
    duplicate = copy.deepcopy(example["records"][0])
    duplicate["id"] = "ambiguous"
    analyze({"action": "ingest", "records": [duplicate]})
    with pytest.raises(ValueError):
        analyze(query())
    with pytest.raises(ValueError):
        analyze({"action": "bad"})
