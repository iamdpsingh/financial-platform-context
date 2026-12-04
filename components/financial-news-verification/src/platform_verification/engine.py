"""Human-annotated numeric claims with exact quotation spans and independent origins."""

import re

from .common import digest, integer, num, obj, precision, rows, stamp, text
from .nlp import semantic_verify_claims


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("mode") == "semantic":
        return semantic_verify_claims(request)

    obj(request, ["claims", "sources", "evidence", "known_at"], ["minimum_origins"])
    known = stamp(request["known_at"])
    minimum = integer(request.get("minimum_origins", 2), 2, 20)
    sources = {}
    claims = {}
    for source in rows(request["sources"], maximum=1000, empty=True):
        obj(source, ["id", "origin", "url", "body", "available_at"])
        identity = text(source["id"])
        text(source["origin"])
        text(source["url"], 2048)
        if (
            identity in sources
            or not isinstance(source["body"], str)
            or len(source["body"]) > 50000
        ):
            raise ValueError("Unique bounded cited sources required")
        if stamp(source["available_at"]) <= known:
            sources[identity] = source
    for claim in rows(request["claims"], maximum=200):
        obj(claim, ["id", "entity", "metric", "period", "unit", "value"])
        identity = text(claim["id"])
        for key in ["entity", "metric", "period", "unit"]:
            text(claim[key])
        num(claim["value"])
        if identity in claims:
            raise ValueError("Duplicate claim")
        claims[identity] = claim
    evidence = {key: [] for key in claims}
    seen = set()
    for item in rows(request["evidence"], maximum=2000, empty=True):
        obj(item, ["claim_id", "source_id", "start", "end", "quote", "value"])
        key = (item["claim_id"], item["source_id"], item["start"], item["end"])
        if key in seen or item["claim_id"] not in claims:
            raise ValueError("Duplicate/unknown claim evidence")
        seen.add(key)
        if item["source_id"] not in sources:
            continue
        source = sources[item["source_id"]]
        start = integer(item["start"], 0, 50000)
        end = integer(item["end"], 1, 50000)
        value = num(item["value"])
        text(item["quote"], 4000)
        if (
            end <= start
            or source["body"][start:end] != item["quote"]
            or not any(
                num(match.group()) == value
                for match in re.finditer(
                    r"(?<![\w.])[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?(?![\w.])",
                    item["quote"],
                )
            )
        ):
            raise ValueError("Unsupported evidence quotation/value annotation")
        supports = value == num(claims[item["claim_id"]]["value"])
        evidence[item["claim_id"]].append(
            {
                "source_id": source["id"],
                "origin": source["origin"],
                "url": source["url"],
                "body_sha256": digest(source["body"].encode()),
                "start": start,
                "end": end,
                "quote": item["quote"],
                "annotated_value": str(value),
                "supports": supports,
            }
        )
    result = []
    for identity, claim in claims.items():
        items = evidence[identity]
        support = {x["origin"] for x in items if x["supports"]}
        against = {x["origin"] for x in items if not x["supports"]}
        status = (
            "disputed"
            if support and against
            else "contradicted_by_supplied_evidence"
            if against
            else "corroborated_reports"
            if len(support) >= minimum
            else "unresolved"
        )
        result.append(
            {
                "claim": claim,
                "status": status,
                "supporting_origins": len(support),
                "contradicting_origins": len(against),
                "evidence": items,
            }
        )
    return {
        "claims": result,
        "limitation": "exact source spans and supplied numeric annotations; corroboration is not truth, semantic extraction/authority/independence must be reviewed",
    }
