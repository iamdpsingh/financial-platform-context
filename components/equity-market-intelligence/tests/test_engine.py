import copy
from decimal import Decimal

import pytest

from platform_equities.engine import analyze


def test_split_dividend_identity_and_asof(example):
    result = analyze(example)
    a, b = result["bars"]
    assert (
        a["split_adjusted_close"] == "50"
        and a["split_adjusted_volume"] == "200"
        and b["price_return"] == "0"
        and Decimal(b["gross_total_return"]) == Decimal(".02")
        and Decimal(b["gross_total_return_index"]) == Decimal("1.02")
    )
    example["known_at"] = "2026-01-03T00:00:00Z"
    result = analyze(example)
    assert len(result["bars"]) == 1 and result["bars"][0]["split_adjusted_close"] == "100"


def test_missing_session_and_delisting(example):
    example["expected_sessions"].insert(1, "2026-01-03")
    result = analyze(example)
    assert (
        result["missing_sessions"] == ["2026-01-03"]
        and result["bars"][1]["gap_before"]
        and result["bars"][1]["gross_total_return_index"] is None
    )
    example["delisting"] = {
        "date": "2026-01-06",
        "cash_per_share": "0",
        "available_at": "2026-01-07T00:00:00Z",
        "citation": "synthetic liquidation",
    }
    assert analyze(example)["terminal_settlement"]["return_from_last_close"] == "-1"
    example["delisting"]["available_at"] = "2099-02-01T00:00:00Z"
    assert analyze(example)["terminal_settlement"] is None
    example["delisting"]["date"] = "2026-01-05"
    with pytest.raises(ValueError):
        analyze(example)


def test_exchange_timezone_boundary(example):
    example["bars"][0]["timestamp"] = "2026-01-03T00:30:00Z"
    example["bars"][0]["available_at"] = "2026-01-03T01:00:00Z"
    assert analyze(example)["bars"][0]["date"] == "2026-01-02"


@pytest.mark.parametrize(
    "mutation",
    [
        "basis",
        "sessions",
        "duplicate",
        "ohlc",
        "availability",
        "unknown_session",
        "action",
        "action_duplicate",
        "first_action",
        "missing_action_bar",
    ],
)
def test_invalid_data(example, mutation):
    if mutation == "basis":
        example["price_basis"] = "adjusted"
    elif mutation == "sessions":
        example["expected_sessions"].reverse()
    elif mutation == "duplicate":
        example["bars"].append(copy.deepcopy(example["bars"][0]))
    elif mutation == "ohlc":
        example["bars"][0]["low"] = "200"
    elif mutation == "availability":
        example["bars"][0]["available_at"] = "2026-01-01T00:00:00Z"
    elif mutation == "unknown_session":
        example["bars"][0]["timestamp"] = "2026-01-03T21:00:00Z"
    elif mutation == "action":
        example["actions"][0]["split_factor"] = "0"
    elif mutation == "action_duplicate":
        example["actions"] *= 2
    elif mutation == "first_action":
        example["actions"][0]["date"] = "2026-01-02"
    else:
        example["bars"].append(
            {
                **example["bars"][-1],
                "timestamp": "2026-01-06T21:00:00Z",
                "available_at": "2026-01-06T22:00:00Z",
            }
        )
        example["expected_sessions"].append("2026-01-06")
        del example["bars"][1]
    with pytest.raises(ValueError):
        analyze(example)
