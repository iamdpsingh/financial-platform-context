import copy
from decimal import Decimal

import pytest

from platform_valuation.engine import analyze, dcf


def test_hand_worked_fcff_and_negative_equity(example):
    result = analyze(example)
    assert (
        Decimal(result["enterprise_value"]) == 1200
        and Decimal(result["equity_value"]) == 1190
        and Decimal(result["per_share"]) == 119
    )
    assumptions = copy.deepcopy(example["assumptions"])
    assumptions["debt"] = "2000"
    assert Decimal(dcf(assumptions)["equity_value"]) == -790
    assumptions["cash_flows"] = ["0"]
    assert dcf(assumptions)["terminal_fraction"] is None


def test_sensitivity_monotonicity_invalid_cell(example):
    result = analyze(
        {**example, "action": "sensitivity", "rates": [".1", ".2"], "growths": ["0", ".1"]}
    )["scenarios"]
    assert result[1]["result"] is None and result[1]["reason"] == "growth_not_below_discount"
    assert Decimal(result[0]["result"]["per_share"]) > Decimal(result[2]["result"]["per_share"])
    assert Decimal(result[3]["result"]["per_share"]) > Decimal(result[2]["result"]["per_share"])


@pytest.mark.parametrize(
    "field,value",
    [
        ("discount_rate", "0"),
        ("terminal_growth", ".1"),
        ("shares", "0"),
        ("currency", "usd"),
        ("cash", "-1"),
        ("cash_flows", []),
        ("cash_flows", [1.1]),
    ],
)
def test_invalid_assumptions(example, field, value):
    example["assumptions"][field] = value
    with pytest.raises(ValueError):
        analyze(example)


def test_comparable_selection_and_median():
    peers = [
        {
            "id": str(i),
            "currency": currency,
            "sector": sector,
            "enterprise_value": ev,
            "ebitda": "10",
            "citation": "synthetic peer",
        }
        for i, currency, sector, ev in [
            (1, "USD", "tech", "100"),
            (2, "USD", "tech", "200"),
            (3, "EUR", "tech", "100"),
            (4, "USD", "oil", "100"),
            (5, "USD", "tech", "-1"),
        ]
    ]
    request = {
        "action": "comparables",
        "comparables": {"currency": "USD", "sector": "tech", "peers": peers, "target_ebitda": "20"},
    }
    result = analyze(request)
    assert (
        result["median_ev_ebitda"] == "15"
        and result["implied_enterprise_value"] == "300"
        and len(result["excluded"]) == 3
    )
    request["comparables"]["peers"] = peers[:1]
    assert analyze(request)["median_ev_ebitda"] == "10"
    request["comparables"]["peers"] = peers[:1] * 2
    with pytest.raises(ValueError):
        analyze(request)
    request["comparables"]["peers"] = peers[2:]
    with pytest.raises(ValueError):
        analyze(request)
    with pytest.raises(ValueError):
        analyze({"action": "unknown"})
