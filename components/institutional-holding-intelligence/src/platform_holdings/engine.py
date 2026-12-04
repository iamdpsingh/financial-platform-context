"""13F information-table normalization and explicitly complete snapshot comparisons."""

import os

from .common import day, num, obj, precision, rows, stamp, text
from .ledger import Ledger, local, value, xml


def parse(raw, unit):
    if unit not in {"USD", "USD_thousands"}:
        raise ValueError("Explicit historical value unit required")
    root = xml(raw)
    if local(root.tag) != "informationTable":
        raise ValueError("13F information table required")
    positions = []
    for index, node in enumerate(root):
        if local(node.tag) != "infoTable":
            raise ValueError("Unexpected holdings element")
        cusip = value(node, "cusip").upper()
        text(cusip, 9)
        if len(cusip) != 9:
            raise ValueError("CUSIP must have 9 characters")
        quantity = num(value(node, "sshPrnamt"), minimum=0)
        kind = value(node, "sshPrnamtType")
        option = value(node, "putCall", False)
        if kind not in {"SH", "PRN"} or option not in {"", "Put", "Call"}:
            raise ValueError("Invalid holding type")
        positions.append(
            {
                "cusip": cusip,
                "issuer_name": value(node, "nameOfIssuer"),
                "class": value(node, "titleOfClass"),
                "quantity": str(quantity),
                "quantity_type": kind,
                "option": option,
                "value_usd": str(
                    num(value(node, "value"), minimum=0) * (1000 if unit == "USD_thousands" else 1)
                ),
                "element_index": index,
            }
        )
    rows(positions)
    return positions


@precision
def analyze(request):
    obj(
        request,
        ["action"],
        [
            "meta",
            "xml",
            "value_unit",
            "complete",
            "known_at",
            "issuer_map",
            "from_period",
            "to_period",
            "split_factors",
        ],
    )
    ledger = Ledger(os.environ.get("HOLDING_ROOT", ".local/holdings"), 19)
    if request["action"] == "ingest":
        if type(request["complete"]) is not bool:
            raise ValueError("Completeness must be explicit")
        return ledger.ingest(
            request["meta"],
            {
                "positions": parse(request["xml"], request["value_unit"]),
                "complete": request["complete"],
                "value_unit": request["value_unit"],
            },
        )
    if request["action"] != "analyze":
        raise ValueError("Unknown action")
    old_period = day(request["from_period"]).isoformat()
    new_period = day(request["to_period"]).isoformat()
    if old_period >= new_period:
        raise ValueError("Ordered reporting periods required")
    mapping = request["issuer_map"]
    splits = request.get("split_factors", {})
    obj(mapping, [], mapping)
    obj(splits, [], splits)
    for cusip, issuer in mapping.items():
        text(cusip, 9)
        text(issuer)
    for issuer, factor in splits.items():
        text(issuer)
        num(factor, minimum=0)
    snapshots = {}
    for record in ledger.known(stamp(request["known_at"])):
        meta = record["meta"]
        period = meta["period"]
        if period not in {old_period, new_period}:
            continue
        key = (meta["entity"], period)
        current = snapshots.setdefault(key, {"positions": {}, "complete": False, "citations": []})
        if meta.get("mode", "original") != "add":
            if current["citations"]:
                raise ValueError("Ambiguous independent filings for same manager/period")
            current["complete"] = record["content"]["complete"]
        current["citations"].append(
            {
                "accession": record["accession"],
                "source_url": meta["source_url"],
                "document_sha256": record["sha256"],
            }
        )
        for position in record["content"]["positions"]:
            cusip = position["cusip"]
            if cusip not in mapping:
                raise ValueError("Explicit issuer mapping required")
            pk = (mapping[cusip], position["class"], position["quantity_type"], position["option"])
            aggregate = current["positions"].setdefault(pk, [num("0"), num("0")])
            aggregate[0] += num(position["quantity"])
            aggregate[1] += num(position["value_usd"])
    result = []
    for manager in sorted({m for m, p in snapshots}):
        old = snapshots.get((manager, old_period))
        new = snapshots.get((manager, new_period))
        if old is None or new is None:
            result.append({"manager": manager, "status": "missing_snapshot"})
            continue
        for pk in sorted(set(old["positions"]) | set(new["positions"])):
            previous = old["positions"].get(pk)
            current = new["positions"].get(pk)
            factor = (
                num(splits.get(pk[0], "1"), minimum=0)
                if pk[2] == "SH" and pk[3] == ""
                else num("1")
            )
            if factor <= 0:
                raise ValueError("Positive split factor required")
            known = (previous is not None or old["complete"]) and (
                current is not None or new["complete"]
            )
            old_q = (previous[0] if previous else num("0")) * factor
            new_q = current[0] if current else num("0")
            result.append(
                {
                    "manager": manager,
                    "issuer": pk[0],
                    "class": pk[1],
                    "quantity_type": pk[2],
                    "option": pk[3],
                    "from_period": old_period,
                    "to_period": new_period,
                    "prior_quantity_adjusted": str(old_q)
                    if previous is not None or old["complete"]
                    else None,
                    "quantity": str(new_q) if current is not None or new["complete"] else None,
                    "change": str(new_q - old_q) if known else None,
                    "status": "comparable" if known else "incomplete_disclosure",
                    "value_usd": str(current[1]) if current else None,
                    "citations": old["citations"] + new["citations"],
                }
            )
    return {
        "changes": result,
        "limitation": "13F disclosed positions are delayed, partial scope; not total institutional ownership or trade dates",
    }
