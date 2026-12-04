import copy

import pytest

from platform_observatory.engine import analyze


def test_compatible_comparison_missing_and_revision(example):
    result = analyze(example)
    assert result["unweighted_mean"] == "150" and result["missing_countries"] == ["CC"]
    newer = copy.deepcopy(example["observations"][0])
    newer.update(
        value="110", available_at="2026-03-01T00:00:00Z", captured_at="2026-03-02T00:00:00Z"
    )
    example["observations"].append(newer)
    assert analyze(example)["unweighted_mean"] == "155"
    example["known_at"] = "2026-01-03T00:00:00Z"
    assert analyze(example)["unweighted_mean"] == "150"
    example["known_at"] = "2025-01-01T00:00:00Z"
    assert analyze(example)["unweighted_mean"] is None


@pytest.mark.parametrize(
    "field,value",
    [
        ("unit", "EUR"),
        ("definition", "different"),
        ("base_year", "2020"),
        ("currency", "EUR"),
        ("frequency", "Q"),
        ("seasonal_adjustment", "SA"),
    ],
)
def test_incompatible_definitions(example, field, value):
    example["observations"][1][field] = value
    with pytest.raises(ValueError):
        analyze(example)


def test_duplicate_metadata_null_and_other_series(example):
    with pytest.raises(ValueError):
        analyze({**example, "countries": ["AA", "AA"]})
    with pytest.raises(ValueError):
        analyze({**example, "observations": example["observations"] * 2})
    example["observations"][0]["captured_at"] = "2025-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        analyze(example)
    example["observations"][0]["captured_at"] = "2026-01-02T00:00:00Z"
    example["observations"][0]["value"] = None
    example["observations"][1]["indicator"] = "OTHER"
    assert analyze(example)["unweighted_mean"] is None
