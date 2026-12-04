import copy
from decimal import Decimal

import pytest

from platform_commodities.engine import analyze, conversion


def test_roll_negative_price_and_unit_identity(example):
    result = analyze(example)
    a, b, c = result["series"]
    assert (
        a["normalized_price"] == "2"
        and a["back_adjusted_price"] == "4"
        and b["normalized_price"] == "1"
        and c["normalized_price"] == "2"
    )
    assert result["roll_gaps"]["2026-01-05"] == "2"
    assert a["contract_notional"] == "84000" and Decimal(conversion("barrel", "gallon_us")) == 42
    assert conversion("metric_ton", "kg") == 1000 and conversion("troy_ounce", "kg") == Decimal(
        ".0311034768"
    )
    same = copy.deepcopy(example)
    same["rolls"] = []
    same["contracts"] = same["contracts"][:1]
    same["observations"] = same["observations"][:2]
    assert analyze(same)["series"][1]["normalized_price"] == "-1"


@pytest.mark.parametrize(
    "mutation",
    [
        "mixed",
        "unit",
        "duplicate_contract",
        "expiry",
        "duplicate_bar",
        "missing_roll",
        "chain",
        "backward",
        "active_missing",
        "expired",
        "unknown_initial",
        "early_availability",
    ],
)
def test_rejects_ambiguous_series(example, mutation):
    if mutation == "mixed":
        example["contracts"][1]["currency"] = "EUR"
    elif mutation == "unit":
        example["target_unit"] = "kg"
    elif mutation == "duplicate_contract":
        example["contracts"].append(example["contracts"][0])
    elif mutation == "expiry":
        example["observations"][0]["date"] = "2026-03-01"
    elif mutation == "duplicate_bar":
        example["observations"].append(example["observations"][0])
    elif mutation == "missing_roll":
        example["observations"].pop(1)
    elif mutation == "chain":
        example["rolls"][0]["from"] = "B"
    elif mutation == "backward":
        example["contracts"][1]["expiry"] = "2026-01-31"
    elif mutation == "active_missing":
        example["observations"].append(
            {
                **example["observations"][-1],
                "contract": "A",
                "date": "2026-01-07",
                "available_at": "2026-01-07T22:00:00Z",
            }
        )
    elif mutation == "expired":
        example["rolls"] = []
        example["observations"].append(
            {
                **example["observations"][-1],
                "date": "2026-02-02",
                "available_at": "2026-02-02T22:00:00Z",
            }
        )
    elif mutation == "unknown_initial":
        example["initial_contract"] = "X"
    else:
        example["observations"][0]["available_at"] = "2026-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        analyze(example)


def test_knowledge_filter(example):
    example["known_at"] = "2026-01-03T00:00:00Z"
    example["rolls"] = []
    assert len(analyze(example)["series"]) == 1
