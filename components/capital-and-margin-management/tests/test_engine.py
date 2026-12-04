from decimal import Decimal

import pytest

from platform_margin.engine import analyze


def test_thresholds_haircuts_margin_call_to_initial(example):
    r = analyze(example)
    assert (
        r["new_risk_allowed"] and not r["maintenance_breached"] and r["initial_required"] == "100.0"
    )
    example["equity"] = "40"
    r = analyze(example)
    assert (
        r["maintenance_breached"]
        and Decimal(r["margin_call_to_initial"]) == 60
        and r["leverage_breached"]
    )
    example["equity"] = "100"
    example["rule"]["haircuts"]["cash"] = ".1"
    r = analyze(example)
    assert (
        not r["new_risk_allowed"]
        and not r["maintenance_breached"]
        and Decimal(r["eligible_collateral"]) == 90
    )
    example["equity"] = "0"
    assert analyze(example)["leverage"] is None


@pytest.mark.parametrize(
    "mutation",
    [
        "future",
        "rates",
        "leverage",
        "duplicate_collateral",
        "unknown_haircut",
        "duplicate_position",
    ],
)
def test_invalid_margin_contract(example, mutation):
    if mutation == "future":
        example["rule"]["effective_at"] = "2099-01-01T00:00:00Z"
    elif mutation == "rates":
        example["rule"]["maintenance_rate"] = ".2"
    elif mutation == "leverage":
        example["rule"]["max_leverage"] = "0"
    elif mutation == "duplicate_collateral":
        example["collateral"] *= 2
    elif mutation == "unknown_haircut":
        example["collateral"][0]["kind"] = "unknown"
    else:
        example["positions"] *= 2
    with pytest.raises(ValueError):
        analyze(example)
