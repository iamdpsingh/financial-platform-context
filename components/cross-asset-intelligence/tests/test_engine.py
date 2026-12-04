import copy

import pytest

from platform_crossasset.engine import analyze


def test_correlations_beta_lag_and_fx(example):
    r = analyze(example)
    p = r["pairs"][0]
    assert (
        p["correlation"] == pytest.approx(1)
        and p["beta_right_on_left"] == pytest.approx(2)
        and p["pair_count"] == 4
    )
    example["lag"] = 1
    assert analyze(example)["pairs"][0]["pair_count"] == 3
    example["assets"][1]["currency"] = "EUR"
    example["assets"][1]["observations"][0]["fx_return_to_base"] = ".1"
    r = analyze(example)
    assert r["base_returns"]["B"]["2026-01-01"] == pytest.approx(0.122)
    example["assets"][1]["observations"].pop()
    assert len(analyze(example)["dropped_dates"]) == 1


def test_missing_constant_future_and_invalid(example):
    example["minimum_pairs"] = 5
    assert analyze(example)["pairs"][0]["reason"] == "insufficient_common_pairs"
    example["minimum_pairs"] = 3
    for r in example["assets"][0]["observations"]:
        r["local_total_return"] = ".01"
    assert analyze(example)["pairs"][0]["reason"] == "constant_series"
    example["known_at"] = "2025-01-01T00:00:00Z"
    assert not analyze(example)["common_dates"]
    for mutation in ["duplicate_asset", "duplicate_date", "bad_return", "bad_fx", "early"]:
        bad = copy.deepcopy(example)
        bad["known_at"] = "2026-06-01T00:00:00Z"
        if mutation == "duplicate_asset":
            bad["assets"] *= 2
        elif mutation == "duplicate_date":
            bad["assets"][0]["observations"] *= 2
        elif mutation == "bad_return":
            bad["assets"][0]["observations"][0]["local_total_return"] = "-1"
        elif mutation == "bad_fx":
            bad["assets"][0]["observations"][0]["fx_return_to_base"] = ".1"
        else:
            bad["assets"][0]["observations"][0]["available_at"] = "2025-01-01T00:00:00Z"
        with pytest.raises(ValueError):
            analyze(bad)
