from decimal import Decimal

import pytest

from platform_inflation.engine import analyze, receipt


def test_hand_worked_basket_pack_and_cpi(example):
    result = analyze(example)
    assert (
        Decimal(result["fixed_basket_index"]) == 120
        and Decimal(result["inflation"]) == Decimal(".2")
        and Decimal(result["difference_percentage_points"]) == 10
        and result["base_expenditure_coverage"] == "1"
    )
    assert (
        result["items"][0]["current_unit_price"] == "2.4"
        and result["items"][0]["base_quantity"] == "2"
    )
    example["current_receipt"]["csv"] = example["current_receipt"]["csv"].replace(
        "bread,5,1,loaf,1.2\n", ""
    )
    with pytest.raises(ValueError):
        analyze(example)
    result = analyze({**example, "missing_policy": "matched-only"})
    assert result["missing_items"] == ["bread"] and Decimal(
        result["base_expenditure_coverage"]
    ) == Decimal(".8")


@pytest.mark.parametrize(
    "mutation",
    [
        "currency",
        "date",
        "unit",
        "map",
        "cpi_date",
        "cpi_zero",
        "empty",
        "header",
        "quantity",
        "duplicate",
        "policy",
    ],
)
def test_rejects_unsafe_comparisons(example, mutation):
    if mutation == "currency":
        example["current_receipt"]["currency"] = "EUR"
    elif mutation == "date":
        example["current_receipt"]["date"] = "2024-01-01"
    elif mutation == "unit":
        example["current_receipt"]["csv"] = example["current_receipt"]["csv"].replace("liter", "kg")
    elif mutation == "map":
        example["item_map"]["bread"] = "milk"
    elif mutation == "cpi_date":
        example["cpi"]["from_date"] = "2024-01-01"
    elif mutation == "cpi_zero":
        example["cpi"]["base"] = "0"
    elif mutation == "empty":
        example["base_receipt"]["csv"] = ""
    elif mutation == "header":
        example["base_receipt"]["csv"] = example["base_receipt"]["csv"].replace("sku", "item")
    elif mutation == "quantity":
        example["base_receipt"]["csv"] = example["base_receipt"]["csv"].replace("milk,2", "milk,0")
    elif mutation == "duplicate":
        example["base_receipt"]["csv"] += "milk,2,1,liter,2\n"
    else:
        example["missing_policy"] = "guess"
    with pytest.raises(ValueError):
        analyze(example)


def test_receipt_bounds(example):
    for raw in [None, "x" * 100001]:
        with pytest.raises(ValueError):
            receipt({**example["base_receipt"], "csv": raw})
    example["base_receipt"]["csv"] = (
        example["base_receipt"]["csv"].replace(",2\n", ",0\n").replace(",1\n", ",0\n")
    )
    with pytest.raises(ValueError):
        analyze(example)
