import copy
from decimal import Decimal

import pytest

from platform_impact.engine import analyze


def test_scenario_assumptions_counterevidence_and_no_causal_claim(example):
    r = analyze(example)["scenarios"][0]
    assert (
        Decimal(r["hypothetical_response"]) == Decimal("-.05")
        and r["status"] == "unvalidated_hypothesis"
    )
    example["channels"][0]["contradicting_evidence"] = copy.deepcopy(
        example["channels"][0]["supporting_evidence"]
    )
    assert analyze(example)["scenarios"][0]["status"] == "contested_hypothesis"


@pytest.mark.parametrize(
    "mutation",
    [
        "event_future",
        "event_order",
        "unit",
        "horizon",
        "assumption_future",
        "evidence_future",
        "no_source",
        "duplicate",
    ],
)
def test_invalid_or_future_evidence(example, mutation):
    c = example["channels"][0]
    if mutation == "event_future":
        example["event"]["available_at"] = "2030-01-01T00:00:00Z"
    elif mutation == "event_order":
        example["event"]["available_at"] = "2025-01-01T00:00:00Z"
    elif mutation == "unit":
        c["shock_unit"] = "different"
    elif mutation == "horizon":
        c["horizon_at"] = "2025-01-01T00:00:00Z"
    elif mutation == "assumption_future":
        c["assumed_at"] = "2030-01-01T00:00:00Z"
    elif mutation == "evidence_future":
        c["supporting_evidence"][0]["available_at"] = "2030-01-01T00:00:00Z"
    elif mutation == "no_source":
        c["supporting_evidence"] = []
    else:
        example["channels"] *= 2
    with pytest.raises(ValueError):
        analyze(example)
