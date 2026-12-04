"""Explicit receipt-line extraction and fixed-base quantity price comparisons."""

import csv
import io

from .common import day, num, obj, precision, rows, text


def receipt(raw):
    obj(raw, ["id", "date", "currency", "csv"])
    text(raw["id"])
    day(raw["date"])
    text(raw["currency"], 3)
    if not isinstance(raw["csv"], str) or len(raw["csv"]) > 100000:
        raise ValueError("Bounded local receipt CSV required")
    reader = csv.DictReader(io.StringIO(raw["csv"]))
    if reader.fieldnames != ["sku", "quantity", "pack_size", "unit", "unit_price"]:
        raise ValueError("Explicit receipt column contract required")
    result = {}
    for index, line in enumerate(reader, 2):
        obj(line, ["sku", "quantity", "pack_size", "unit", "unit_price"])
        sku = text(line["sku"])
        unit = text(line["unit"])
        quantity = num(line["quantity"], minimum=0)
        pack = num(line["pack_size"], minimum=0)
        price = num(line["unit_price"], minimum=0)
        if sku in result or quantity <= 0 or pack <= 0:
            raise ValueError("Unique receipt items and positive quantities/packs required")
        result[sku] = {
            "quantity_base_units": quantity * pack,
            "price_per_base_unit": price / pack,
            "unit": unit,
            "citation": {"receipt_id": raw["id"], "line": index},
        }
    rows(list(result.values()), maximum=1000)
    return result


@precision
def analyze(request):
    obj(request, ["base_receipt", "current_receipt", "item_map", "cpi"], ["missing_policy"])
    base_raw, current_raw = request["base_receipt"], request["current_receipt"]
    base = receipt(base_raw)
    current = receipt(current_raw)
    if base_raw["currency"] != current_raw["currency"] or day(base_raw["date"]) >= day(
        current_raw["date"]
    ):
        raise ValueError("Same currency and ordered dates required")
    mapping = request["item_map"]
    obj(mapping, base)
    targets = list(mapping.values())
    if len(set(targets)) != len(targets):
        raise ValueError("One-to-one explicit item matching required")
    policy = request.get("missing_policy", "error")
    if policy not in {"error", "matched-only"}:
        raise ValueError("Missing-item policy required")
    numerator = denominator = full_base = num("0")
    details = []
    missing = []
    for sku, old in base.items():
        full_base += old["quantity_base_units"] * old["price_per_base_unit"]
        target = mapping[sku]
        if target not in current:
            if policy == "error":
                raise ValueError("Missing matched basket item")
            missing.append(sku)
            continue
        new = current[target]
        if old["unit"] != new["unit"]:
            raise ValueError("Explicit compatible item units required")
        cost = old["quantity_base_units"] * old["price_per_base_unit"]
        denominator += cost
        numerator += old["quantity_base_units"] * new["price_per_base_unit"]
        details.append(
            {
                "base_sku": sku,
                "current_sku": target,
                "base_quantity": str(old["quantity_base_units"]),
                "base_unit_price": str(old["price_per_base_unit"]),
                "current_unit_price": str(new["price_per_base_unit"]),
                "citations": [old["citation"], new["citation"]],
            }
        )
    if denominator <= 0 or full_base <= 0:
        raise ValueError("Positive nonempty base expenditure required")
    cpi = request["cpi"]
    obj(cpi, ["base", "current", "from_date", "to_date", "citation"])
    text(cpi["citation"], 2048)
    if cpi["from_date"] != base_raw["date"] or cpi["to_date"] != current_raw["date"]:
        raise ValueError("Comparable CPI dates must be explicit")
    old_cpi = num(cpi["base"], minimum=0)
    new_cpi = num(cpi["current"], minimum=0)
    if min(old_cpi, new_cpi) <= 0:
        raise ValueError("Positive CPI levels required")
    personal = numerator / denominator - 1
    benchmark = new_cpi / old_cpi - 1
    return {
        "currency": base_raw["currency"],
        "fixed_basket_index": str((1 + personal) * 100),
        "inflation": str(personal),
        "cpi_change": str(benchmark),
        "difference_percentage_points": str((personal - benchmark) * 100),
        "base_expenditure_coverage": str(denominator / full_base),
        "missing_items": missing,
        "items": details,
        "cpi_citation": cpi["citation"],
        "privacy": "local structured receipts only; no images uploaded or merchant/person profiling",
    }
