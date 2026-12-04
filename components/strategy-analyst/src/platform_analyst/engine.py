"""Structured independent assumption review; no semantic investment judgment."""

from .common import day, integer, num, obj, precision, rows, stamp, text
from .protocol import specification


@precision
def analyze(r):
    obj(
        r,
        [
            "spec",
            "as_of",
            "training_end",
            "validation_start",
            "test_start",
            "trials",
            "holdout_registered",
            "zero_cost_reason",
            "evidence",
        ],
    )
    sha = specification(r["spec"])
    known = stamp(r["as_of"])
    findings = []
    if not day(r["training_end"]) < day(r["validation_start"]) < day(r["test_start"]):
        findings.append("overlapping_or_unordered_samples")
    trials = integer(r["trials"], 1, 1000000)
    if trials > 1:
        findings.append("multiple_testing_adjustment_required")
    if type(r["holdout_registered"]) is not bool:
        raise ValueError("Boolean holdout registration required")
    if not r["holdout_registered"]:
        findings.append("holdout_not_preregistered")
    if num(r["spec"]["cost_bps"]) == 0 and not r["zero_cost_reason"]:
        findings.append("unjustified_zero_cost")
    if r["zero_cost_reason"]:
        text(r["zero_cost_reason"], 2000)
    ids = set()
    for e in rows(r["evidence"], 100, empty=True):
        obj(e, ["id", "quote", "available_at", "sample"])
        identity = text(e["id"])
        text(e["quote"], 2000)
        if identity in ids or e["sample"] not in {"training", "validation", "test"}:
            raise ValueError("Unique typed evidence required")
        ids.add(identity)
        if stamp(e["available_at"]) > known:
            findings.append("future_unavailable_evidence")
        if e["sample"] == "test":
            findings.append("test_sample_used_in_design")
        if e["sample"] == "training" and stamp(e["available_at"])[:10] > r["training_end"]:
            findings.append("training_evidence_after_cutoff")
        if e["sample"] == "validation" and stamp(e["available_at"])[:10] >= r["test_start"]:
            findings.append("validation_evidence_after_cutoff")
    if not ids:
        findings.append("missing_supporting_evidence")
    return {
        "spec_sha256": sha,
        "findings": sorted(set(findings)),
        "passed": not findings,
        "interpretation": "Structured temporal/cost/research hygiene review; no semantic alpha validation",
    }
