import math

import pytest

from platform_montecarlo.engine import analyze


def test_reproducibility_analytic_moments_and_degenerate_cases(example):
    result = analyze(example)
    assert analyze(example) == result
    assert result["analytic_mean_pnl"] == pytest.approx(15) and result[
        "analytic_standard_deviation"
    ] == pytest.approx(1000 * math.sqrt(0.0325))
    assert abs(result["mean_pnl"] - 15) < 5 * result["standard_error_mean"]
    example.update(mean_returns=[".1"], covariance=[["0"]], weights=["1"])
    r = analyze(example)
    assert (
        r["standard_deviation"] == 0
        and r["mean_pnl"] == 100
        and r["normal_95_mean_interval"] == [100, 100]
    )
    example.update(
        mean_returns=["0", "0"], covariance=[["1", "1"], ["1", "1"]], weights=["1", "-1"]
    )
    assert analyze(example)["standard_deviation"] == 0


@pytest.mark.parametrize(
    "mutation", ["dimension", "square", "symmetry", "negative", "degenerate", "nav"]
)
def test_covariance_guards(example, mutation):
    if mutation == "dimension":
        example["weights"] = ["1"]
    elif mutation == "square":
        example["covariance"] = [["1"]]
    elif mutation == "symmetry":
        example["covariance"][0][1] = ".1"
    elif mutation == "negative":
        example["covariance"][0][0] = "-1"
    elif mutation == "degenerate":
        example["covariance"] = [["0", "1"], ["1", "1"]]
    else:
        example["nav"] = "0"
    with pytest.raises(ValueError):
        analyze(example)
