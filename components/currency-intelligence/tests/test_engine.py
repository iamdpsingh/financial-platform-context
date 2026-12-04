from decimal import Decimal

import pytest

from platform_fx.engine import analyze, currency


def test_reference_cross_inversion_aggregate_rounding(example):
    result = analyze(example)
    assert result["rounded_total"] == "22.00" and Decimal(
        result["positions"][1]["rate_target_per_source"]
    ) == Decimal(".01")
    example["target_currency"] = "EUR"
    example["positions"] = [{"id": "u", "currency": "USD", "amount": "1.2"}]
    assert analyze(example)["rounded_total"] == "1.00"
    example["positions"] = [{"id": "u", "currency": "EUR", "amount": "1.005"}]
    assert analyze(example)["rounded_total"] == "1.00"
    example["positions"][0]["amount"] = "-1.015"
    assert analyze(example)["rounded_total"] == "-1.02"


@pytest.mark.parametrize(
    "mutation",
    [
        "stale",
        "future",
        "missing",
        "duplicate",
        "reference",
        "negative",
        "duplicate_position",
        "early",
    ],
)
def test_bad_quote_contract(example, mutation):
    if mutation == "stale":
        example["known_at"] = "2026-01-03T00:00:00Z"
    elif mutation == "future":
        example["quotes"][0]["available_at"] = "2027-01-01T00:00:00Z"
    elif mutation == "missing":
        example["quotes"].pop()
    elif mutation == "duplicate":
        example["quotes"] *= 2
    elif mutation == "reference":
        example["quotes"][0]["currency"] = "EUR"
    elif mutation == "negative":
        example["quotes"][0]["units_per_reference"] = "0"
    elif mutation == "duplicate_position":
        example["positions"] *= 2
    else:
        example["quotes"][0]["available_at"] = "2025-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        analyze(example)


def test_currency_guard():
    for value in ["usd", "US", "ĀĀĀ", 1]:
        with pytest.raises(ValueError):
            currency(value)
