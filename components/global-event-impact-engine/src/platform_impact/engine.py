"""Explicit scenario hypotheses with ordered evidence, not causal prediction."""

from .common import num, obj, precision, rows, stamp, text


@precision
def analyze(request):
    obj(request, ["event", "channels", "known_at"])
    event = request["event"]
    obj(event, ["id", "occurred_at", "available_at", "shock", "shock_unit", "citation"])
    text(event["id"])
    text(event["shock_unit"])
    text(event["citation"], 2048)
    occurred = stamp(event["occurred_at"])
    available = stamp(event["available_at"])
    known = stamp(request["known_at"])
    shock = num(event["shock"])
    if available < occurred or available > known:
        raise ValueError("Event not known at scenario cutoff")
    results = []
    ids = set()
    for channel in rows(request["channels"], maximum=100):
        obj(
            channel,
            [
                "id",
                "asset",
                "shock_unit",
                "response_unit",
                "coefficient",
                "assumed_at",
                "horizon_at",
                "supporting_evidence",
                "contradicting_evidence",
                "assumption",
            ],
        )
        identity = text(channel["id"])
        text(channel["asset"])
        text(channel["response_unit"])
        text(channel["assumption"], 4000)
        coefficient = num(channel["coefficient"], minimum=-100, maximum=100)
        if (
            identity in ids
            or channel["shock_unit"] != event["shock_unit"]
            or stamp(channel["assumed_at"]) > known
            or stamp(channel["horizon_at"]) <= occurred
        ):
            raise ValueError("Invalid scenario identity/unit/time")
        ids.add(identity)
        for side in ["supporting_evidence", "contradicting_evidence"]:
            for evidence in rows(channel[side], maximum=100, empty=True):
                obj(evidence, ["citation", "available_at", "quote"])
                text(evidence["citation"], 2048)
                text(evidence["quote"], 4000)
                if stamp(evidence["available_at"]) > known:
                    raise ValueError("Future evidence excluded")
        if not channel["supporting_evidence"]:
            raise ValueError("At least one explicit scenario source required")
        results.append(
            {
                "id": identity,
                "asset": channel["asset"],
                "hypothetical_response": str(shock * coefficient),
                "response_unit": channel["response_unit"],
                "horizon_at": stamp(channel["horizon_at"]),
                "coefficient": str(coefficient),
                "assumption": channel["assumption"],
                "evidence": {
                    "supporting": channel["supporting_evidence"],
                    "contradicting": channel["contradicting_evidence"],
                },
                "status": "contested_hypothesis"
                if channel["contradicting_evidence"]
                else "unvalidated_hypothesis",
            }
        )
    return {
        "event_id": event["id"],
        "event_citation": event["citation"],
        "scenarios": results,
        "limitation": "operator-specified association coefficients; no empirical causality, probability or return forecast established",
    }
