from decimal import Decimal

import pytest

from platform_exposure.engine import analyze


def test_replacing_lookthrough_and_signed_derivative_mapping(example):
    r = analyze(example)
    assert (
        r["net_exposure"] == "1000.0"
        and r["gross_leverage"] == "1.0"
        and r["by_category"]["country"]["US"]["amount"] == "600.0"
        and len(r["leaves"]) == 3
    )
    derivative = {
        "id": "put",
        "kind": "option",
        "base_value": "10",
        "base_delta_exposure": "-300",
        "country": None,
        "sector": None,
        "currency": "USD",
        "lookthrough": [],
    }
    example["positions"].append(derivative)
    r = analyze(example)
    assert (
        Decimal(r["net_exposure"]) == 700
        and Decimal(r["gross_exposure"]) == 1300
        and r["by_category"]["country"]["UNKNOWN"]["amount"] == "-300"
    )
    assert sum(Decimal(v["amount"]) for v in r["by_category"]["sector"].values()) == Decimal(
        r["net_exposure"]
    )


@pytest.mark.parametrize("mutation", ["nav", "duplicate", "kind", "nonfund", "weights"])
def test_bad_classification_and_weights(example, mutation):
    if mutation == "nav":
        example["nav"] = "0"
    elif mutation == "duplicate":
        example["positions"] *= 2
    elif mutation == "kind":
        example["positions"][0]["kind"] = "unknown"
    elif mutation == "nonfund":
        example["positions"][0]["kind"] = "equity"
    else:
        example["positions"][0]["lookthrough"][0]["weight"] = ".6"
    with pytest.raises(ValueError):
        analyze(example)
