import copy

import pytest

from platform_sentiment.engine import analyze


def test_entity_time_decay_dedup_source_weight_and_no_data(example):
    r = analyze(example)
    assert (
        r["score"] == 0
        and r["effective_weight"] == pytest.approx(1)
        and r["largest_origin_weight_share"] == pytest.approx(0.5)
    )
    example["source_weights"]["origin2"] = "0"
    assert analyze(example)["score"] == pytest.approx(0.5)
    duplicate = copy.deepcopy(example["items"][0])
    duplicate["id"] = "duplicate"
    example["items"].append(duplicate)
    assert analyze(example)["excluded"] == 1
    example["entity"] = "OTHER"
    assert analyze(example)["score"] is None
    example["entity"] = "SYN"
    example["as_of"] = "2026-02-01T00:00:00Z"
    assert analyze(example)["score"] is None
    example["as_of"] = "2025-01-01T00:00:00Z"
    assert analyze(example)["excluded"] == 3


@pytest.mark.parametrize("mutation", ["duplicate", "time", "weight", "conflict", "score"])
def test_bad_annotations(example, mutation):
    if mutation == "duplicate":
        example["items"] *= 2
    elif mutation == "time":
        example["items"][0]["available_at"] = "2025-01-01T00:00:00Z"
    elif mutation == "weight":
        example["source_weights"].pop("origin1")
    elif mutation == "conflict":
        other = copy.deepcopy(example["items"][0])
        other.update(id="other", score="-.5")
        example["items"].append(other)
    else:
        example["items"][0]["score"] = "2"
    with pytest.raises(ValueError):
        analyze(example)
