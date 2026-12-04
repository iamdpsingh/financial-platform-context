import copy

import pytest

from platform_scout.engine import analyze


def test_templates_dedup_citations_decimal_novelty(example):
    out = analyze(example)
    assert len(out["candidates"]) == 2
    assert all(c["evidence_ids"] == ["synthetic"] for c in out["candidates"])
    example["known_fingerprints"] = [out["candidates"][0]["fingerprint"]]
    assert len(analyze(example)["candidates"]) == 1
    example["thresholds"] = ["0.0100", "0.01"]
    example["windows"] = [2, 2]
    assert len(analyze(example)["candidates"]) == 1
    example["known_fingerprints"] = [v["fingerprint"] for v in out["candidates"]]
    assert analyze(example)["candidates"] == []


def test_future_and_duplicate_evidence_rejected(example):
    for edit in [
        lambda r: r["evidence"][0].update(available_at="2099-01-01T00:00:00Z"),
        lambda r: r["evidence"].append(copy.deepcopy(r["evidence"][0])),
    ]:
        r = copy.deepcopy(example)
        edit(r)
        with pytest.raises(ValueError):
            analyze(r)
    example["thresholds"] = ["0"]
    assert len(analyze(example)["candidates"]) == 2
