import pytest

from platform_regimes.engine import analyze


def test_causal_prefix_and_confirmation(example):
    full = analyze(example)["history"]
    assert (
        full[0]["reason"] == "warmup"
        and full[2]["state"] == "unknown"
        and full[3]["state"] == "bullish"
    )
    for n in range(1, len(example["observations"]) + 1):
        assert (
            analyze({**example, "observations": example["observations"][:n]})["history"] == full[:n]
        )
    example["known_at"] = "2026-01-03T23:00:00Z"
    assert len(analyze(example)["history"]) == 3


@pytest.mark.parametrize(
    "values,threshold,state",
    [
        (["-.02"] * 6, ".3", "bearish"),
        ([".001"] * 6, ".3", "sideways"),
        ([".1", "-.1"] * 3, ".01", "volatile"),
    ],
)
def test_declared_regimes(example, values, threshold, state):
    for r, value in zip(example["observations"], values, strict=True):
        r["return"] = value
    example["volatility_threshold"] = threshold
    assert analyze(example)["history"][-1]["state"] == state


def test_order_and_time_guards(example):
    example["observations"].reverse()
    with pytest.raises(ValueError):
        analyze(example)
    example["observations"].reverse()
    example["observations"][0]["available_at"] = "2025-01-01T00:00:00Z"
    with pytest.raises(ValueError):
        analyze(example)
