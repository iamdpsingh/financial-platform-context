"""Tests for heterogeneous multi-agent market digital twin and stylized-fact diagnostics."""

import pytest

from platform_twin.engine import analyze


def test_heterogeneous_market_stylized_facts():
    res = analyze(
        {
            "mode": "heterogeneous",
            "seed": 42,
            "steps": 250,
            "initial_price": 100.0,
            "n_value": 5,
            "n_momentum": 6,
            "n_noise": 8,
        }
    )
    assert res["mode"] == "heterogeneous"
    assert len(res["prices"]) == 251
    assert all(p > 0 for p in res["prices"])
    facts = res["stylized_facts"]
    assert facts["volatility_per_step"] > 0
    assert -1.0 <= facts["abs_return_acf_lag1"] <= 1.0

    with pytest.raises(ValueError):
        analyze({"mode": "heterogeneous", "steps": 5})
