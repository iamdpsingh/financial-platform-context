import pytest

from platform_alternative.engine import analyze


def test_aggregate_adapter_coverage_and_missingness(example):
    r = analyze(example)
    assert (
        r["observations"][0]["value"] == "10"
        and r["observations"][0]["coverage"] == "0.5"
        and r["missing_cells"] == [{"region": "BB", "period": "2026-01-01"}]
    )
    for kind in ["employment", "search"]:
        assert analyze({**example, "kind": kind})["expected_cells"] == 2
    example["known_at"] = "2026-01-01T12:00:00Z"
    assert not analyze(example)["observations"]
    example["known_at"] = "2026-06-01T00:00:00Z"
    example["csv"] = example["csv"].replace(",10,5,", ",,5,")
    assert analyze(example)["observations"][0]["value"] is None


@pytest.mark.parametrize(
    "mutation",
    ["license", "use", "kind", "header", "coverage", "time", "duplicate", "grid", "size"],
)
def test_rejects_bad_source_contract(example, mutation):
    if mutation == "license":
        example["license"] = ""
    elif mutation == "use":
        example["allowed_use"] = "unknown"
    elif mutation == "kind":
        example["kind"] = "individual_tracking"
    elif mutation == "header":
        example["csv"] = example["csv"].replace("region", "location")
    elif mutation == "coverage":
        example["csv"] = example["csv"].replace(",5,10,", ",11,10,")
    elif mutation == "time":
        example["csv"] = example["csv"].replace("2026-01-02T", "2025-01-02T")
    elif mutation == "duplicate":
        example["csv"] += example["csv"].splitlines(True)[1]
    elif mutation == "grid":
        example["regions"] *= 2
    else:
        example["csv"] = "x" * 1000001
    with pytest.raises(ValueError):
        analyze(example)
