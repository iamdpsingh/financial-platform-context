import copy
from decimal import Decimal

import pytest

from platform_twin.engine import analyze


def test_seed_reproduction_market_interaction_fees_and_conservation(example):
    first = analyze(example)
    assert first == analyze(copy.deepcopy(example))
    assert first["trades"] and first["moments"]["volume"] > 0 and Decimal(first["fees"]) > 0
    assert Decimal(first["cash_residual"]) == 0 and first["inventory_residual"] == 0
    assert all(t["buyer"] != t["seller"] for t in first["trades"])
    assert all(
        Decimal(p["cash"]) >= 0 and p["inventory"] >= 0 for p in first["participants"].values()
    )
    assert first["reference_comparison"]["within_supplied_tolerance"]
    example["participants"].reverse()
    assert analyze(example)["trades"] == first["trades"]


def test_shock_sensitivity_disconnected_illiquid_and_reference_limits(example):
    before = analyze(example)
    example["fundamental_ticks"] = [200] * 8
    assert analyze(example)["mark_ticks"] != before["mark_ticks"]
    example["reference_moments"] = {
        "mean_return": "10",
        "return_stdev": "10",
        "tolerance": "0",
        "source": "synthetic mismatch",
    }
    assert not analyze(example)["reference_comparison"]["within_supplied_tolerance"]
    example["reference_moments"] = None
    for p in example["participants"]:
        p["cash"] = "0"
        p["inventory"] = 0
    out = analyze(example)
    assert out["trades"] == [] and out["reference_comparison"] is None
    example["steps"] = 1
    example["fundamental_ticks"] = [100]
    assert analyze(example)["moments"]["return_stdev"] == 0


def test_invalid_agent_and_dimension_contracts(example):
    for edit in [
        lambda r: r.update(fundamental_ticks=[]),
        lambda r: r["participants"][0].update(style="external_code"),
        lambda r: r["participants"].append(copy.deepcopy(r["participants"][0])),
        lambda r: r.update(participants=r["participants"][:1]),
    ]:
        r = copy.deepcopy(example)
        edit(r)
        with pytest.raises(ValueError):
            analyze(r)
