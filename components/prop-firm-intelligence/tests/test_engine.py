import pytest

from platform_propfirm.engine import analyze


def test_sampled_rules_profit_fee_and_daily_equity_loss(example):
    r = analyze(example)
    assert (
        r["profit_target_achieved"]
        and not r["breached"]
        and r["net_balance_change_after_fee"] == "100"
    )
    example["samples"][1].update(balance="1000", open_pnl="-51")
    r = analyze(example)
    assert r["breached"] and r["history"][1]["breaches"] == ["daily_loss"]
    example["samples"][1]["open_pnl"] = "-50"
    assert not analyze(example)["breached"]
    example["samples"][1]["open_pnl"] = "-101"
    assert "total_loss" in analyze(example)["history"][1]["breaches"]


def test_midnight_timezone_dst_and_balance_vs_equity_reset(example):
    example["rules"]["effective_at"] = "2026-01-01T00:00:00Z"
    example["samples"] = [
        {
            "timestamp": "2026-03-28T23:00:00Z",
            "balance": "1000",
            "open_pnl": "-40",
            "costs": "0",
            "traded": False,
        },
        {
            "timestamp": "2026-03-29T22:00:00Z",
            "balance": "1000",
            "open_pnl": "-60",
            "costs": "0",
            "traded": True,
        },
    ]
    r = analyze(example)
    assert (
        r["history"][0]["local_day"] == "2026-03-29"
        and r["history"][1]["local_day"] == "2026-03-30"
        and r["breached"]
    )
    example["rules"]["daily_basis"] = "equity_at_reset"
    assert not analyze(example)["breached"]
    example["rules"]["total_basis"] = "trailing_balance"
    example["samples"][0]["balance"] = "1100"
    example["samples"][0]["open_pnl"] = "0"
    example["samples"][1].update(balance="1000", open_pnl="-1")
    assert analyze(example)["breached"]
    example["rules"]["total_basis"] = "trailing_equity"
    example["samples"][0]["open_pnl"] = "50"
    assert analyze(example)["breached"]


@pytest.mark.parametrize(
    "mutation", ["reset", "order", "rule", "basis", "initial", "future_effective"]
)
def test_rejects_unknown_reset_and_rule_state(example, mutation):
    if mutation == "reset":
        example["samples"][0]["timestamp"] = "2026-01-02T00:00:00Z"
    elif mutation == "order":
        example["samples"].reverse()
    elif mutation == "rule":
        example["rules"]["total_basis"] = "unknown"
    elif mutation == "basis":
        example["rules"]["daily_basis"] = "unknown"
    elif mutation == "initial":
        example["rules"]["initial_balance"] = "0"
    else:
        example["rules"]["effective_at"] = "2030-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        analyze(example)
