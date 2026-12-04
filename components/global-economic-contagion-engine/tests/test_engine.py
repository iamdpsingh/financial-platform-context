from decimal import Decimal

import pytest

from platform_contagion.engine import analyze


def test_zero_shock_conservation_and_cycle(example):
    result = analyze(example)
    assert (
        Decimal(result["absorbed_mass"]) == 100
        and Decimal(result["remaining_mass"]) == 0
        and Decimal(result["conservation_residual"]) == 0
    )
    assert Decimal(result["cumulative_walk_exposure"]["BB"]) == 50
    example["links"].append({"from": "BB", "to": "AA", "weight": "1", "citation": "synthetic loop"})
    example["steps"] = 100
    result = analyze(example)
    assert (
        result["converged"]
        and abs(Decimal(result["conservation_residual"])) < Decimal("1e-40")
        and Decimal(result["cumulative_walk_exposure"]["AA"]) > 100
    )
    example["shock"] = {"AA": "0"}
    assert Decimal(analyze(example)["absorbed_mass"]) == 0
    example["shock"] = {"AA": "100"}
    example["steps"] = 1
    assert not analyze(example)["converged"]
    example["damping"] = "0"
    assert Decimal(analyze(example)["remaining_mass"]) == 0


@pytest.mark.parametrize(
    "mutation",
    ["country", "damping", "tolerance", "allocation", "duplicate", "unknown", "negative"],
)
def test_invalid_network(example, mutation):
    if mutation == "country":
        example["countries"] *= 2
    elif mutation == "damping":
        example["damping"] = "1"
    elif mutation == "tolerance":
        example["tolerance"] = "0"
    elif mutation == "allocation":
        example["links"].append({"from": "AA", "to": "AA", "weight": ".1", "citation": "x"})
    elif mutation == "duplicate":
        example["links"] *= 2
    elif mutation == "unknown":
        example["links"][0]["to"] = "unknown"
    else:
        example["shock"]["AA"] = "-1"
    with pytest.raises(ValueError):
        analyze(example)
