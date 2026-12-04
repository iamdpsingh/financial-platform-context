import copy
from decimal import Decimal

import pytest

from platform_fundamentals.engine import analyze


def test_hand_worked_ratios_and_restatement(example):
    result = analyze(example)["statements"][0]
    assert Decimal(result["metrics"]["gross_margin"]) == Decimal(".4")
    assert (
        result["metrics"]["eps"] == "1"
        and result["metrics"]["free_cash_flow"] == "130"
        and result["balance_residual"] == "0"
    )
    revised = copy.deepcopy(example["statements"][0])
    revised.update(
        revision="restated", available_at="2026-02-01T00:00:00Z", captured_at="2026-02-02T00:00:00Z"
    )
    revised["values"]["revenue"] = "1100"
    example["statements"].append(revised)
    assert analyze(example)["statements"][0]["revision"] == "restated"
    example["known_at"] = "2026-01-08T00:00:00Z"
    assert analyze(example)["statements"][0]["revision"] == "original"
    example["known_at"] = "2026-01-06T00:00:00Z"
    assert analyze(example)["statements"] == []


def test_comparisons_and_missing_values(example):
    raw = example["statements"][0]
    next = copy.deepcopy(raw)
    next.update(
        period_start="2026-01-01",
        period_end="2026-12-31",
        available_at="2027-01-01T00:00:00Z",
        captured_at="2027-01-02T00:00:00Z",
    )
    next["values"]["revenue"] = "1200"
    example["statements"].append(next)
    assert Decimal(analyze(example)["comparisons"][0]["revenue_growth"]) == Decimal(".2")
    next["currency"] = "EUR"
    assert analyze(example)["comparisons"][0]["reason"] == "currency_mismatch"
    next["currency"] = "USD"
    next["period_start"] = "2026-10-01"
    assert analyze(example)["comparisons"][0]["reason"] == "incomparable_fiscal_periods"
    raw["values"]["revenue"] = "0"
    raw["values"]["operating_cash_flow"] = None
    raw["values"]["equity"] = "-1"
    ratios = analyze(example)["statements"][0]["metrics"]
    assert (
        ratios["gross_margin"] is None
        and ratios["free_cash_flow"] is None
        and ratios["debt_to_equity"] is None
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("currency", "usd"),
        ("period_start", "2027-01-01"),
        ("captured_at", "2026-01-01T00:00:00Z"),
        ("entity", ""),
        ("revision", ""),
    ],
)
def test_bad_metadata(example, field, value):
    example["statements"][0][field] = value
    with pytest.raises(ValueError):
        analyze(example)


def test_duplicates_unknown_missing_citation_negative(example):
    raw = example["statements"][0]
    for changed in [copy.deepcopy(raw), {**raw, "revision": "ambiguous"}]:
        with pytest.raises(ValueError):
            analyze({**example, "statements": [raw, changed]})
    for field in ["shares", "cash", "debt"]:
        changed = copy.deepcopy(raw)
        changed["values"][field] = "-1"
        with pytest.raises(ValueError):
            analyze({**example, "statements": [changed]})
    changed = copy.deepcopy(raw)
    changed["values"]["unsupported"] = "1"
    with pytest.raises(ValueError):
        analyze({**example, "statements": [changed]})
    del raw["citations"]["revenue"]
    with pytest.raises(ValueError):
        analyze(example)


def test_multiple_entities_no_spurious_comparison(example):
    other = copy.deepcopy(example["statements"][0])
    other["entity"] = "2"
    example["statements"].append(other)
    assert analyze(example)["comparisons"] == []


def test_late_old_capture_cannot_replace_newer_publication(example):
    original = example["statements"][0]
    original["captured_at"] = "2026-05-01T00:00:00Z"
    newer = copy.deepcopy(original)
    newer.update(
        revision="restated", available_at="2026-02-01T00:00:00Z", captured_at="2026-02-02T00:00:00Z"
    )
    newer["values"]["revenue"] = "1200"
    assert (
        analyze({**example, "statements": [newer, original]})["statements"][0]["revision"]
        == "restated"
    )
