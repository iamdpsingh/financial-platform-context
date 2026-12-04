import copy

import pytest

from platform_reconciliation.engine import analyze


def test_exact_dedup_mismatch_missing_and_cash_position_breaks(example):
    assert analyze(example)["reconciled"]
    example["external"] *= 2
    r = analyze(example)
    assert r["reconciled"] and r["duplicate_external"] == ["e1"]
    example["external"] = example["external"][:1]
    example["external"][0]["price"] = "101"
    r = analyze(example)
    assert r["breaks"][0]["fields"] == ["price"] and r["cash_differences"]["USD"] == "5"
    assert analyze({**example, "tolerance": "1"})["reconciled"]
    example["external"] = []
    r = analyze(example)
    assert r["breaks"][0]["kind"] == "missing_external" and r["position_differences"]["SYN"] == "5"
    example["external"] = example["internal"]
    example["internal"] = []
    assert analyze(example)["breaks"][0]["kind"] == "missing_internal"


def test_conflicting_or_invalid_duplicates(example):
    duplicate = copy.deepcopy(example["internal"][0])
    duplicate["fee"] = "2"
    example["internal"].append(duplicate)
    with pytest.raises(ValueError):
        analyze(example)
    example["internal"] = example["internal"][:1]
    example["internal"][0]["side"] = "bad"
    with pytest.raises(ValueError):
        analyze(example)
