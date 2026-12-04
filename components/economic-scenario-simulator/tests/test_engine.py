import copy
from decimal import Decimal

import pytest

from platform_scenario.engine import analyze


def test_baseline_lag_units_and_independent_mapping(example):
    out = analyze(example)
    baseline, stressed = out["scenarios"]
    assert all(
        list(map(Decimal, p["baseline"])) == list(map(Decimal, p["stressed"]))
        for p in baseline["paths"]
    )
    equity, rate = stressed["paths"]
    assert list(map(Decimal, equity["stressed"])) == [80, 60]
    assert list(map(Decimal, rate["stressed"])) == [Decimal(".04"), Decimal(".05")]
    assert rate["unit"] == "rate_fraction"
    assert out == analyze(copy.deepcopy(example)) and len(out["assumptions_sha256"]) == 64


def test_superposition_order_invariance_and_sensitivity(example):
    example["drivers"].append({"id": "policy", "unit": "severity", "source_ids": ["synthetic"]})
    example["scenarios"][0]["shocks"].append({"id": "policy", "changes": ["1", "1"]})
    example["mappings"].append(
        {
            "driver": "policy",
            "factor": "equity",
            "coefficient": ".1",
            "lag": 0,
            "source_ids": ["synthetic"],
        }
    )
    example["scales"] = ["1", "2"]
    out = analyze(example)["scenarios"]
    assert list(map(Decimal, out[0]["paths"][0]["stressed"])) == [90, 70]
    assert list(map(Decimal, out[1]["paths"][0]["stressed"])) == [80, 40]
    for key in ["drivers", "factors", "mappings", "scales"]:
        example[key].reverse()
    example["scenarios"][0]["shocks"].reverse()
    assert analyze(example)["scenarios"] == out


@pytest.mark.parametrize(
    "mutation",
    [
        lambda r: r.update(dates=["2026-01-01", "2027-02-01"]),
        lambda r: r.update(dates=["2027-02-01", "2027-01-01"]),
        lambda r: r["factors"][0].update(response="automatic"),
        lambda r: r["factors"][0].update(minimum="1001"),
        lambda r: r["factors"][0].update(baseline=["0", "100"]),
        lambda r: r["factors"][0].update(baseline=["100"]),
        lambda r: r["mappings"].append(copy.deepcopy(r["mappings"][0])),
        lambda r: r["mappings"][0].update(driver="unknown"),
        lambda r: r["mappings"][0].update(lag=2),
        lambda r: r.update(scales=["1", "1.0"]),
        lambda r: r["scenarios"][0].update(kind="forecast"),
        lambda r: r["scenarios"][0].update(shocks=[{"id": "other", "changes": ["1", "1"]}]),
        lambda r: r["scenarios"][0]["shocks"][0].update(changes=["1"]),
        lambda r: r.update(mappings=[]),
        lambda r: r.update(scales=["3"]),
    ],
)
def test_invalid_combinations_fail_closed(example, mutation):
    mutation(example)
    with pytest.raises(ValueError):
        analyze(example)


def test_explicit_zero_unmapped_and_historical_label(example):
    example["mappings"] = []
    example["scenarios"][0]["shocks"][0]["changes"] = ["0", "0"]
    example["scenarios"][0]["kind"] = "historical"
    assert analyze(example)["scenarios"][1]["paths"][0]["change"] == ["0", "0"]


def test_cross_product_budget_precedes_evaluation(example):
    example["dates"] = [f"2027-{m:02}-01" for m in range(1, 13)]
    for factor in example["factors"]:
        factor["baseline"] *= 6
    example["factors"] = [dict(example["factors"][0], id=f"f{i}") for i in range(100)]
    example["mappings"] = []
    example["scenarios"] = [dict(example["scenarios"][0], id=f"s{i}") for i in range(100)]
    with pytest.raises(ValueError, match="budget"):
        analyze(example)
