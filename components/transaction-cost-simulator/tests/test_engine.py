from decimal import Decimal

import pytest

from platform_costs.engine import analyze


def test_hand_cost_components_buy_sell_and_cash(example):
    r = analyze(example)
    assert (
        Decimal(r["execution_price"]) == Decimal("101.1")
        and Decimal(r["commission"]) == Decimal(".1")
        and Decimal(r["total_cost_vs_reference"]) == Decimal("11.1")
        and Decimal(r["cash_change"]) == Decimal("-1011.1")
    )
    example["side"] = "sell"
    r = analyze(example)
    assert Decimal(r["execution_price"]) == Decimal("98.9") and Decimal(
        r["cash_change"]
    ) == Decimal("988.9")
    example.update(half_spread="0", slippage_bps="0", commission_per_unit="0")
    assert Decimal(analyze(example)["total_cost_vs_reference"]) == 0
    example.update(impact_bps="100", quantity="1000", minimum_commission="5")
    r = analyze(example)
    assert Decimal(r["impact_cost"]) == 1000 and Decimal(r["commission"]) == 5
    example["commission_bps"] = "10"
    assert Decimal(analyze(example)["commission"]) == Decimal("99")


@pytest.mark.parametrize(
    "change",
    [
        {"quote_basis": "executable"},
        {"quantity": "0"},
        {"volume": "0"},
        {"side": "bad"},
        {"side": "sell", "slippage_bps": "10000"},
        {"impact_bps": "NaN"},
    ],
)
def test_invalid_cost_conventions(example, change):
    with pytest.raises(ValueError):
        analyze({**example, **change})
