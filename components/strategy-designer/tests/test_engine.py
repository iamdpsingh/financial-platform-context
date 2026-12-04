import pytest

from platform_designer.engine import analyze


def test_reproducible_formal_spec_and_bad_references(example):
    out = analyze(example)
    assert (
        out["status"] == "specified"
        and out["spec"] == example["spec"]
        and len(out["spec_sha256"]) == 64
    )
    assert analyze(example) == out
    example["evidence_ids"] *= 2
    with pytest.raises(ValueError):
        analyze(example)
