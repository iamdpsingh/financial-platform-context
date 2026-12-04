import pytest

from platform_verification.engine import analyze


def test_exact_spans_independence_conflict_and_abstention(example):
    r = analyze(example)["claims"][0]
    assert (
        r["status"] == "corroborated_reports"
        and r["supporting_origins"] == 2
        and len(r["evidence"][0]["body_sha256"]) == 64
    )
    example["sources"][1]["origin"] = "origin1"
    assert analyze(example)["claims"][0]["status"] == "unresolved"
    example["sources"][1]["origin"] = "origin2"
    example["sources"][1]["body"] = example["sources"][1]["body"].replace("10", "11")
    example["evidence"][1].update(quote=example["sources"][1]["body"], value="11")
    assert analyze(example)["claims"][0]["status"] == "disputed"
    example["evidence"] = example["evidence"][1:]
    assert analyze(example)["claims"][0]["status"] == "contradicted_by_supplied_evidence"
    example["known_at"] = "2025-01-01T00:00:00Z"
    assert analyze(example)["claims"][0]["status"] == "unresolved"


@pytest.mark.parametrize(
    "mutation", ["source", "claim", "evidence", "span", "quote", "value", "unknown_claim"]
)
def test_bad_provenance(example, mutation):
    if mutation == "source":
        example["sources"] *= 2
    elif mutation == "claim":
        example["claims"] *= 2
    elif mutation == "evidence":
        example["evidence"] *= 2
    elif mutation == "span":
        example["evidence"][0]["end"] = 1
    elif mutation == "quote":
        example["evidence"][0]["quote"] = "invented"
    elif mutation == "value":
        example["evidence"][0]["value"] = "123"
    else:
        example["evidence"][0]["claim_id"] = "unknown"
    with pytest.raises(ValueError):
        analyze(example)


def test_complete_number_tokens_not_numeric_substrings(example):
    example["evidence"][0]["value"] = "1"
    with pytest.raises(ValueError):
        analyze(example)
    example["evidence"][0]["value"] = "1e1"
    assert analyze(example)["claims"][0]["status"] == "corroborated_reports"
