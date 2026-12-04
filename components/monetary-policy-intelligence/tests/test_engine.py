import copy

import pytest

from platform_policy.engine import analyze


def query(**kw):
    return {
        "action": "as-of",
        "bank": "SYNBANK",
        "known_at": "2099-01-01T00:00:00Z",
        "effective_at": "2026-02-01T00:00:00Z",
        **kw,
    }


def test_announced_effective_cited_revisions(example):
    receipt = analyze(example)["receipts"][0]
    assert analyze(query())["rate"] == ".05"
    early = analyze(query(effective_at="2026-01-01T12:00:00Z"))
    assert early["rate"] is None and len(early["announced_future_decisions"]) == 1
    revised = copy.deepcopy(example["records"][0])
    revised["id"] = "revision"
    revised["available_at"] = "2026-03-01T00:00:00Z"
    revised["payload"].update(revision="v2", rate=".06")
    analyze({"action": "ingest", "records": [revised]})
    assert (
        analyze(query())["rate"] == ".06"
        and analyze(query(known_at=receipt["captured_at"]))["rate"] == ".05"
    )
    assert analyze(query(bank="other"))["rate"] is None


@pytest.mark.parametrize("mutation", ["quote", "effective", "available", "rate"])
def test_bad_policy(example, mutation):
    p = example["records"][0]["payload"]
    if mutation == "quote":
        p["excerpts"][0]["quote"] = "invented"
    elif mutation == "effective":
        p["effective_at"] = "2025-01-01T00:00:00Z"
    elif mutation == "available":
        example["records"][0]["available_at"] = "2025-01-01T00:00:00Z"
    else:
        p["rate"] = "NaN"
    with pytest.raises(ValueError):
        analyze(example)


def test_ambiguous_effective_and_revision(example):
    analyze(example)
    other = copy.deepcopy(example["records"][0])
    other["id"] = "other"
    other["payload"]["decision_id"] = "d2"
    analyze({"action": "ingest", "records": [other]})
    with pytest.raises(ValueError):
        analyze(query())
    other = copy.deepcopy(example["records"][0])
    other["id"] = "ambiguous"
    analyze({"action": "ingest", "records": [other]})
    with pytest.raises(ValueError):
        analyze(query())
    with pytest.raises(ValueError):
        analyze({"action": "bad"})
