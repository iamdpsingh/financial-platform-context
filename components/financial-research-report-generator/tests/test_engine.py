from decimal import Decimal

import pytest

from platform_reports.engine import analyze


def test_numeric_claims_traceability_reproduction_and_escaping(example):
    r = analyze(example)
    assert (
        Decimal(r["calculated_facts"]["gross_profit"]["value"]) == 40
        and Decimal(r["calculated_facts"]["margin"]["value"]) == Decimal(".4")
        and analyze(example) == r
    )
    assert r["calculated_facts"]["margin"]["citations"] == [
        "synthetic statement #cost",
        "synthetic statement #revenue",
    ]
    quote = {
        "id": "quote",
        "label": "<script>",
        "kind": "quote",
        "value": "<script>alert(1)</script>",
        "unit": "text",
        "available_at": "2026-01-01T00:00:00Z",
        "citation": "source[1]",
        "source_text": "<script>alert(1)</script>",
    }
    example["facts"].append(quote)
    r = analyze(example)
    assert "<script>" not in r["markdown"] and "&lt;script&gt;" in r["markdown"]
    example["calculations"] = [
        {"id": "total", "operation": "sum", "inputs": ["revenue", "cost"], "unit": "USD"}
    ]
    assert analyze(example)["calculated_facts"]["total"]["value"] == "160"


@pytest.mark.parametrize(
    "mutation",
    [
        "future",
        "duplicate",
        "kind",
        "quote",
        "formula",
        "units",
        "zero",
        "duplicate_calculation",
        "nonnumeric",
    ],
)
def test_unsupported_or_inconsistent_report_claims(example, mutation):
    if mutation == "future":
        example["facts"][0]["available_at"] = "2099-01-01T00:00:00Z"
    elif mutation == "duplicate":
        example["facts"] *= 2
    elif mutation == "kind":
        example["facts"][0]["kind"] = "generated"
    elif mutation == "quote":
        example["facts"][0].update(kind="quote", value="invented")
    elif mutation == "formula":
        example["calculations"][0]["operation"] = "eval"
    elif mutation == "units":
        example["facts"][0]["unit"] = "EUR"
    elif mutation == "zero":
        example["facts"][0]["value"] = "0"
        example["facts"][0]["source_text"] = "Synthetic revenue 0 USD."
    elif mutation == "duplicate_calculation":
        example["calculations"] *= 2
    else:
        example["facts"][0].update(kind="quote", value="Synthetic annotated statement.")
    with pytest.raises(ValueError):
        analyze(example)


def test_numeric_source_token_boundary_enforced(example):
    example["facts"][0]["value"] = "10"
    with pytest.raises(ValueError):
        analyze(example)
