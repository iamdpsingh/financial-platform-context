import copy

import pytest

from platform_forecasting.engine import analyze


def test_rolling_hand_trend_baseline_intervals_and_no_leakage(example):
    r = analyze(example)
    assert (
        [f["forecast"] for f in r["forecasts"]] == [70, 80]
        and r["mae"] == 0
        and r["naive_baseline_mae"] == 15
        and r["empirical_interval_coverage"] == 1
    )
    revised = copy.deepcopy(example["observations"][5])
    revised.update(
        available_at="2025-09-01T00:00:00Z",
        captured_at="2025-09-02T00:00:00Z",
        revision="revised",
        value="600",
    )
    example["observations"].append(revised)
    assert [f["forecast"] for f in analyze(example)["forecasts"]] == [70, 80]
    example["model"] = "naive"
    assert analyze(example)["forecasts"][0]["forecast"] == 60
    example["model"] = "seasonal-naive"
    assert [f["forecast"] for f in analyze(example)["forecasts"]] == [50, 60]
    example["known_at"] = "2025-06-05T00:00:00Z"
    assert analyze(example)["evaluated_count"] == 0


@pytest.mark.parametrize(
    "mutation",
    [
        "grid",
        "model",
        "duplicate",
        "capture",
        "period",
        "short",
        "gap",
        "future_origin",
        "future_grid",
    ],
)
def test_vintage_guards(example, mutation):
    if mutation == "grid":
        example["periods"].pop(1)
    elif mutation == "model":
        example["model"] = "unregistered"
    elif mutation == "duplicate":
        example["observations"] *= 2
    elif mutation == "capture":
        example["observations"][0]["captured_at"] = "2024-01-01T00:00:00Z"
    elif mutation == "period":
        example["observations"][0]["available_at"] = "2024-01-01T00:00:00Z"
    elif mutation == "short":
        example["origins"] = ["2025-02-01T00:00:00Z"]
    elif mutation == "gap":
        example["observations"].pop(2)
    elif mutation == "future_origin":
        example["origins"] = ["2030-01-01T00:00:00Z"]
    else:
        example["horizon"] = 24
    with pytest.raises(ValueError):
        analyze(example)


def test_insufficient_innovations_and_first_release_truth(example):
    example["origins"] = ["2025-02-04T00:00:00Z"]
    assert analyze(example)["forecasts"][0]["normal_95_interval"] is None
    revised = copy.deepcopy(example["observations"][2])
    revised.update(
        available_at="2025-10-01T00:00:00Z",
        captured_at="2025-10-02T00:00:00Z",
        revision="v2",
        value="300",
    )
    example["observations"].append(revised)
    assert analyze(example)["forecasts"][0]["first_release_actual"] == 30
