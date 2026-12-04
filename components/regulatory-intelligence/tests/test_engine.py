import copy

import pytest

from platform_regulatory.engine import analyze


def query(**kw):
    return {
        "action": "as-of",
        "known_at": "2099-01-01T00:00:00Z",
        "effective_at": "2026-04-01T00:00:00Z",
        "jurisdiction": "AA",
        **kw,
    }


def test_diffs_effective_withdrawal_and_asof(example):
    captured = analyze(example)["receipts"][0]["captured_at"]
    assert analyze(query())["rules"][0]["effective_under_supplied_status"]
    assert not analyze(query(effective_at="2026-01-01T00:00:00Z"))["rules"][0][
        "effective_under_supplied_status"
    ]
    amended = copy.deepcopy(example["records"][0])
    amended["id"] = "amendment"
    amended["available_at"] = "2026-03-01T00:00:00Z"
    amended["payload"].update(revision="v2", text="Synthetic threshold is 20.")
    analyze({"action": "ingest", "records": [amended]})
    result = analyze(query())["rules"][0]
    assert any("+Synthetic threshold is 20." in line for line in result["changes"][0]["diff"])
    withdrawn = copy.deepcopy(amended)
    withdrawn["id"] = "withdrawn"
    withdrawn["available_at"] = "2026-05-01T00:00:00Z"
    withdrawn["payload"].update(revision="v3", status="withdrawn", effective_at=None)
    analyze({"action": "ingest", "records": [withdrawn]})
    assert not analyze(query())["rules"][0]["effective_under_supplied_status"]
    assert (
        analyze(query(known_at=captured))["rules"][0]["latest_notice"]["id"]
        == example["records"][0]["id"]
    )
    assert not analyze(query(jurisdiction="OTHER"))["rules"]


def test_invalid_notices_and_ambiguity(example):
    for field, value in [
        ("status", "legal_advice"),
        ("effective_at", None),
        ("text", ""),
        ("published_at", "2030-01-01T00:00:00Z"),
    ]:
        bad = copy.deepcopy(example)
        bad["records"][0]["payload"][field] = value
        with pytest.raises(ValueError):
            analyze(bad)
    analyze(example)
    other = copy.deepcopy(example["records"][0])
    other["id"] = "other"
    analyze({"action": "ingest", "records": [other]})
    with pytest.raises(ValueError):
        analyze(query())
    with pytest.raises(ValueError):
        analyze({"action": "bad"})
