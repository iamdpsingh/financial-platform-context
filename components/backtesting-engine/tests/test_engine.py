from decimal import Decimal

import pytest

from platform_backtest.engine import analyze


def test_next_open_hand_accounting_and_no_lookahead(example):
    r = analyze(example)
    assert (
        len(r["trades"]) == 1
        and r["trades"][0]["open_at"] == "2026-01-02T09:00:00.000000Z"
        and r["trades"][0]["price"] == "110"
        and r["final_equity"] == "1045"
    )
    assert r["equity_curve"][0]["quantity"] == "0"
    example["signals"][0]["available_at"] = "2026-01-02T09:00:00Z"
    r = analyze(example)
    assert r["trades"][0]["open_at"] == "2026-01-03T09:00:00.000000Z" and r["final_equity"] == "995"
    assert (
        analyze({**example, "bars": example["bars"][:2]})["equity_curve"] == r["equity_curve"][:2]
    )


def test_split_dividend_terminal_and_participation(example):
    example["bars"][2].update(split_factor="2", open="60", close="60", dividend_per_share="1")
    example["signals"].append(
        {
            "id": "keep_split",
            "decided_at": "2026-01-02T16:00:00Z",
            "available_at": "2026-01-02T16:01:00Z",
            "target_quantity": 10,
        }
    )
    r = analyze(example)
    assert r["final_equity"] == "1055"
    example["bars"][2].update(tradable=False, terminal_cash_per_share="0")
    assert analyze(example)["final_equity"] == "455"
    example["bars"][2]["tradable"] = True
    example["bars"][2]["terminal_cash_per_share"] = None
    example["max_participation"] = ".01"
    r = analyze(example)
    assert all(Decimal(t["quantity"]) <= 1 for t in r["trades"])
    example["initial_cash"] = "50"
    example["max_participation"] = "1"
    assert not analyze(example)["trades"]


@pytest.mark.parametrize(
    "mutation", ["cash", "time", "signal", "duplicate", "terminal", "negative", "post_delist"]
)
def test_invalid_inputs(example, mutation):
    if mutation == "cash":
        example["initial_cash"] = "0"
    elif mutation == "time":
        example["bars"][0]["available_at"] = "2025-01-01T00:00:00Z"
    elif mutation == "signal":
        example["signals"][0]["available_at"] = "2025-01-01T00:00:00Z"
    elif mutation == "duplicate":
        example["signals"] *= 2
    elif mutation == "terminal":
        example["bars"][0]["terminal_cash_per_share"] = "10"
    elif mutation == "negative":
        example["slippage_bps"] = "-1"
    else:
        example["bars"][0].update(tradable=False, terminal_cash_per_share="0")
    with pytest.raises(ValueError):
        analyze(example)
