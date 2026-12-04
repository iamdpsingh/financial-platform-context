from decimal import Decimal

import pytest

from platform_microstructure.engine import analyze


def test_hand_worked_book_and_signed_execution(example):
    r = analyze(example)
    assert (
        r["book_state"] == "normal"
        and r["spread"] == "2"
        and r["mid"] == "100"
        and Decimal(r["imbalance"]) == Decimal(".25")
        and r["executions"][0]["effective_spread"] == "2"
    )
    example["executions"][0].update(side="sell", price="99")
    assert analyze(example)["executions"][0]["cost_vs_arrival"] == "2"
    example["asks"][0]["price_ticks"] = 99
    assert analyze(example)["book_state"] == "locked"
    example["asks"][0]["price_ticks"] = 98
    assert analyze(example)["book_state"] == "crossed"
    example["asks"] = []
    assert analyze(example)["spread"] is None
    example["bids"] = []
    assert analyze(example)["imbalance"] is None


@pytest.mark.parametrize("mutation", ["units", "duplicate", "sort", "trade", "reference"])
def test_bad_book(example, mutation):
    if mutation == "units":
        example["tick_size"] = "0"
    elif mutation == "duplicate":
        example["bids"] *= 2
    elif mutation == "sort":
        example["bids"].append({"price_ticks": 100, "quantity_lots": 1})
    elif mutation == "trade":
        example["executions"] *= 2
    else:
        example["executions"][0]["arrival_mid"] = "0"
    with pytest.raises(ValueError):
        analyze(example)
