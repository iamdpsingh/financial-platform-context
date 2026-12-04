import pytest

from platform_builder.engine import analyze


def test_safe_reproducible_build_interpretation_and_invalid_action(example, history):
    built = analyze(example)
    assert analyze(example) == built and built["artifact"]["schema"] == "safe-strategy-v1"
    out = analyze(
        {
            "action": "run",
            "artifact": built["artifact"],
            "history": history,
            "decision_at": "2026-12-04T12:00:00Z",
            "position": 0,
        }
    )
    assert out["artifact_sha256"] == built["artifact_sha256"] and out["order"]["quantity"] == 2
    with pytest.raises(ValueError):
        analyze(
            {
                "action": "exec",
                "artifact": built["artifact"],
                "history": history,
                "decision_at": "2026-12-04T12:00:00Z",
                "position": 0,
            }
        )
