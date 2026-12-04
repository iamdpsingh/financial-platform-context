import pytest

from platform_analyst.engine import analyze


def test_independent_seeded_hygiene_faults(example):
    assert analyze(example)["passed"]
    example["evidence"][0]["available_at"] = "2026-12-02T00:00:00Z"
    assert "training_evidence_after_cutoff" in analyze(example)["findings"]
    example["evidence"][0]["sample"] = "validation"
    example["evidence"][0]["available_at"] = "2026-12-03T00:00:00Z"
    assert "validation_evidence_after_cutoff" in analyze(example)["findings"]
    example["evidence"][0].update(available_at="2026-12-01T00:00:00Z", sample="training")
    example["training_end"] = example["validation_start"]
    example["trials"] = 20
    example["holdout_registered"] = False
    example["spec"]["cost_bps"] = "0"
    example["evidence"][0].update(available_at="2099-01-01T00:00:00Z", sample="test")
    findings = analyze(example)["findings"]
    assert set(findings) == {
        "overlapping_or_unordered_samples",
        "multiple_testing_adjustment_required",
        "holdout_not_preregistered",
        "unjustified_zero_cost",
        "future_unavailable_evidence",
        "test_sample_used_in_design",
    }
    example["evidence"] = []
    example["zero_cost_reason"] = "Hypothetical zero-cost sensitivity only"
    assert "missing_supporting_evidence" in analyze(example)["findings"]
    example["holdout_registered"] = "yes"
    with pytest.raises(ValueError):
        analyze(example)


def test_duplicate_or_unknown_evidence_type_rejected(example):
    example["evidence"] *= 2
    with pytest.raises(ValueError):
        analyze(example)
