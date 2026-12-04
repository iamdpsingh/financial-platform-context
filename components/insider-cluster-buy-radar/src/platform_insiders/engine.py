"""Explicit Form 4 non-derivative purchase clusters, with disclosure-time gates."""

import os
from datetime import timedelta

from .common import day, integer, num, obj, precision, rows, stamp
from .ledger import Ledger, local, value, xml


def parse(raw, meta):
    root = xml(raw)
    if local(root.tag) != "ownershipDocument" or value(root, "documentType") not in {"4", "4/A"}:
        raise ValueError("Form 4 required")
    issuer = value(root, "issuerCik")
    if issuer.lstrip("0") != meta["entity"].lstrip("0"):
        raise ValueError("Issuer mismatch")
    owners = sorted(
        {value(n, "rptOwnerCik") for n in root.iter() if local(n.tag) == "reportingOwner"}
    )
    rows(owners, maximum=20)
    transactions = []
    for i, node in enumerate(root.iter()):
        if local(node.tag) != "nonDerivativeTransaction":
            continue
        code = value(node, "transactionCode")
        side = value(node, "transactionAcquiredDisposedCode")
        date = value(node, "transactionDate")
        day(date)
        shares = num(value(node, "transactionShares"), minimum=0)
        price_raw = value(node, "transactionPricePerShare", False)
        price = num(price_raw, minimum=0) if price_raw else None
        transactions.append(
            {
                "issuer": issuer,
                "owners": owners,
                "transaction_date": date,
                "code": code,
                "side": side,
                "shares": str(shares),
                "price": None if price is None else str(price),
                "value": None if price is None else str(shares * price),
                "security": value(node, "securityTitle"),
                "qualifying": code == "P"
                and side == "A"
                and shares > 0
                and price is not None
                and price > 0,
                "citation": {
                    "accession": meta["accession"],
                    "source_url": meta["source_url"],
                    "element_index": i,
                },
            }
        )
    return transactions


@precision
def analyze(request):
    obj(
        request,
        ["action"],
        ["meta", "xml", "known_at", "window_days", "minimum_insiders", "minimum_value", "currency"],
    )
    ledger = Ledger(os.environ.get("INSIDER_ROOT", ".local/insiders"), 18)
    if request["action"] == "ingest":
        if request.get("currency") != "USD":
            raise ValueError("Explicit USD Form 4 price convention required")
        if request["meta"].get("mode", "original") == "add":
            raise ValueError("Form4 amendment must explicitly replace")
        transactions = parse(request["xml"], request["meta"])
        result = ledger.ingest(request["meta"], transactions)
        return {**result, "transactions": len(transactions)}
    if request["action"] != "analyze":
        raise ValueError("Unknown action")
    cutoff = stamp(request["known_at"])
    width = integer(request.get("window_days", 10), 1, 90)
    minimum = integer(request.get("minimum_insiders", 2), 2, 20)
    threshold = num(request.get("minimum_value", "0"), minimum=0)
    records = ledger.known(cutoff)
    purchases = []
    seen = set()
    excluded = 0
    for record in records:
        for tx in record["content"]:
            if not tx["qualifying"]:
                excluded += 1
                continue
            # A single joint report cannot manufacture several independently buying insiders.
            if len(tx["owners"]) != 1:
                excluded += 1
                continue
            if day(tx["transaction_date"]) > day(record["available_at"][:10]):
                raise ValueError("Transaction after disclosure")
            key = (
                tx["issuer"],
                tuple(tx["owners"]),
                tx["transaction_date"],
                tx["security"],
                tx["shares"],
                tx["price"],
            )
            if key in seen:
                continue
            seen.add(key)
            purchases.append(
                {
                    **tx,
                    "available_at": record["available_at"],
                    "captured_at": record["captured_at"],
                    "document_sha256": record["sha256"],
                }
            )
    clusters = []
    for issuer in sorted({t["issuer"] for t in purchases}):
        group = sorted(
            [t for t in purchases if t["issuer"] == issuer], key=lambda t: t["transaction_date"]
        )
        for end in sorted({t["transaction_date"] for t in group}):
            start = day(end) - timedelta(days=width - 1)
            members = [t for t in group if start <= day(t["transaction_date"]) <= day(end)]
            owners = sorted({t["owners"][0] for t in members})
            total = sum((num(t["value"]) for t in members), num("0"))
            if len(owners) >= minimum and total >= threshold:
                clusters.append(
                    {
                        "issuer": issuer,
                        "start": start.isoformat(),
                        "end": end,
                        "insiders": owners,
                        "purchase_value": str(total),
                        "transactions": members,
                    }
                )
    return {
        "clusters": clusters,
        "qualifying_purchases": len(purchases),
        "excluded_transactions": excluded,
        "currency": "USD",
        "interpretation": "reported non-derivative purchases; no intent or return prediction",
    }
