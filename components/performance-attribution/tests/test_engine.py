from decimal import Decimal

import pytest

from platform_attribution.engine import analyze


def test_hand_brinson_period_and_exact_multiperiod_link(example):
    r = analyze(example)
    p = r["periods"][0]
    assert (
        Decimal(p["portfolio_return"]) == Decimal(".067")
        and Decimal(p["benchmark_return"]) == Decimal(".06")
        and abs(Decimal(p["residual"])) < Decimal("1e-40")
    )
    assert (
        Decimal(p["effects"]["allocation"]) == Decimal(".004")
        and Decimal(p["effects"]["selection"]) == 0
        and Decimal(p["effects"]["interaction"]) == Decimal(".004")
        and Decimal(p["effects"]["fees"]) == Decimal("-.001")
    )
    assert abs(
        sum(Decimal(v) for v in r["linked_effects"].values())
        - Decimal(r["cumulative_active_return"])
    ) < Decimal("1e-40")
    example["periods"][0]["sectors"][0]["portfolio_fx_return"] = ".1"
    assert Decimal(analyze(example)["periods"][0]["portfolio_return"]) == Decimal(".133")


@pytest.mark.parametrize("mutation", ["cashflow", "order", "duplicate", "weights", "return"])
def test_attribution_rejects_inconsistent_periods(example, mutation):
    if mutation == "cashflow":
        example["periods"][0]["cash_flow"] = "1"
    elif mutation == "order":
        example["periods"].reverse()
    elif mutation == "duplicate":
        example["periods"][0]["sectors"] *= 2
    elif mutation == "weights":
        example["periods"][0]["sectors"][0]["portfolio_weight"] = ".7"
    else:
        example["periods"][0]["sectors"][0]["portfolio_local_return"] = "-2"
    with pytest.raises(ValueError):
        analyze(example)
