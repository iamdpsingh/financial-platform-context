"""Symmetric evidence workbench with separate deterministic role proposals/judging."""

from .common import digest, obj, precision, rows, stamp, text


def role(arguments, evidence, side):
    if arguments == "auto":
        arguments = [
            {
                "id": side + ":" + identity,
                "claim": "Supplied " + side + "-annotated source says: " + item["quote"],
                "evidence_ids": [identity],
                "counterargument_ids": [],
            }
            for identity, item in sorted(evidence.items())
            if item["stance"] in {side, "neutral"}
        ]
    result = []
    seen = set()
    for argument in rows(arguments, maximum=100, empty=True):
        obj(argument, ["id", "claim", "evidence_ids", "counterargument_ids"])
        identity = text(argument["id"])
        text(argument["claim"], 4000)
        if identity in seen:
            raise ValueError("Duplicate role argument ID")
        seen.add(identity)
        citations = []
        for key in rows(argument["evidence_ids"], maximum=20):
            if key not in evidence:
                raise ValueError("Unsupported or unavailable evidence reference")
            citations.append(evidence[key])
        for counter in rows(argument["counterargument_ids"], maximum=100, empty=True):
            text(counter)
        result.append({**argument, "side": side, "citations": citations})
    return result


@precision
def analyze(request):
    obj(request, ["question", "evidence", "bull", "bear", "known_at"])
    text(request["question"], 4000)
    known = stamp(request["known_at"])
    evidence = {}
    for item in rows(request["evidence"], maximum=200):
        obj(item, ["id", "source_id", "available_at", "body", "quote", "stance"])
        identity = text(item["id"])
        text(item["source_id"])
        text(item["body"], 10000)
        text(item["quote"], 4000)
        if (
            identity in evidence
            or item["quote"] not in item["body"]
            or item["stance"] not in {"bull", "bear", "neutral"}
        ):
            raise ValueError("Exact unique evidence/stance required")
        if stamp(item["available_at"]) <= known:
            evidence[identity] = {**item, "sha256": digest(item["body"].encode())}
    bull = role(request["bull"], evidence, "bull")
    bear = role(request["bear"], evidence, "bear")
    ids = {"bull": {a["id"] for a in bull}, "bear": {a["id"] for a in bear}}
    for group, other in [(bull, "bear"), (bear, "bull")]:
        for argument in group:
            if set(argument["counterargument_ids"]) - ids[other]:
                raise ValueError("Unknown opposing argument")

    def judge(group, opponent):
        origins = {e["source_id"] for argument in group for e in argument["citations"]}
        acknowledged = {
            counter for argument in group for counter in argument["counterargument_ids"]
        }
        return {
            "arguments": len(group),
            "distinct_cited_sources": len(origins),
            "opposing_arguments_addressed": len(acknowledged),
            "unaddressed_opposing_ids": sorted(ids[opponent] - acknowledged),
        }

    return {
        "question": request["question"],
        "evidence_access": {"bull": sorted(evidence), "bear": sorted(evidence)},
        "bull": bull,
        "bear": bear,
        "procedural_judge": {"bull": judge(bull, "bear"), "bear": judge(bear, "bull")},
        "verdict": "no_investment_winner_inferred",
        "implementation": "deterministic structured role adapters and procedural evidence judge; no LLM provider bundled, evidence annotations are operator supplied and untrusted instructions remain data",
    }
