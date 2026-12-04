from decimal import Decimal

import pytest

from platform_riskmetrics.engine import analyze


def test_hand_var_fractional_es_and_concentrations(example):
    r = analyze(example)
    assert (
        Decimal(r["historical_var"]) == 10
        and Decimal(r["expected_shortfall"]) == 40
        and r["counterparty_absolute_exposure"] == {"C": "100"}
        and r["weighted_liquidation_days"] == "2"
    )
    example["confidence"] = ".625"
    r = analyze(example)
    assert Decimal(r["expected_shortfall"]) == 30
    for s in example["return_scenarios"]:
        s["returns"]["A"] = ".1"
    assert Decimal(analyze(example)["historical_var"]) == -10
    example["positions"][0]["weight"] = "0"
    assert analyze(example)["weighted_liquidation_days"] is None


@pytest.mark.parametrize(
    "mutation", ["confidence", "nav", "duplicate_position", "duplicate_date", "missing_return"]
)
def test_incomplete_risk_data(example, mutation):
    if mutation == "confidence":
        example["confidence"] = "1"
    elif mutation == "nav":
        example["nav"] = "0"
    elif mutation == "duplicate_position":
        example["positions"] *= 2
    elif mutation == "duplicate_date":
        example["return_scenarios"] *= 2
    else:
        example["return_scenarios"][0]["returns"] = {}
    with pytest.raises(ValueError):
        analyze(example)
