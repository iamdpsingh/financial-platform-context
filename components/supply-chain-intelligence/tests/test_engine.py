import copy
from decimal import Decimal

import pytest

from platform_supply.engine import analyze


def test_hand_worked_exposure_cycles_and_coverage(example):
    result = analyze(example)
    assert (
        Decimal(result["paths"][1]["path_exposure"]) == Decimal(".2")
        and result["unmapped_input_share"]["B"] == "0.5"
    )
    link = copy.deepcopy(example["links"][0])
    link.update(id="ca", supplier="C", customer="A", input_share=".3")
    example["links"].append(link)
    r = analyze(example)
    assert r["cycle_edges_not_followed"] == ["ca"] and len(r["paths"]) == 2
    example["effective_at"] = "2025-01-01T00:00:00Z"
    assert not analyze(example)["paths"]


@pytest.mark.parametrize(
    "mutation", ["duplicate_company", "unknown", "self", "duplicate", "interval", "weight"]
)
def test_bad_links(example, mutation):
    if mutation == "duplicate_company":
        example["companies"] *= 2
    elif mutation == "unknown":
        example["links"][0]["customer"] = "unknown"
    elif mutation == "self":
        example["links"][0]["customer"] = "A"
    elif mutation == "duplicate":
        example["links"] *= 2
    elif mutation == "interval":
        example["links"][0]["valid_to"] = "2025-01-01T00:00:00Z"
    else:
        example["links"].append(
            {**example["links"][0], "id": "cb", "supplier": "C", "input_share": ".6"}
        )
    with pytest.raises(ValueError):
        analyze(example)


def test_unavailable_and_missing_supplier_coverage(example):
    example["links"][0]["available_at"] = "2030-01-01T00:00:00Z"
    r = analyze(example)
    assert not r["paths"] and r["unmapped_input_share"]["B"] == "1"
    example["links"][0]["available_at"] = "2026-01-01T00:00:00Z"
    example["links"][0]["valid_to"] = "2026-02-01T00:00:00Z"
    assert not analyze(example)["paths"]
