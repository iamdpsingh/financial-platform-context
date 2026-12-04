"""Entity-specific time-decayed aggregation of cited, supplied sentiment annotations."""

import math
from datetime import datetime

from .common import digest, integer, num, obj, precision, rows, stamp, text
from .nlp import classify_and_aggregate, score_texts


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("mode") in {
        "classify_and_aggregate",
        "score_texts",
    }:
        if request["mode"] == "score_texts":
            examples = (
                [(e["text"], int(e["label"])) for e in request["training_examples"]]
                if "training_examples" in request
                else None
            )
            return {
                "mode": "score_texts",
                "predictions": score_texts(request["texts"], examples=examples),
            }
        return classify_and_aggregate(request)

    obj(
        request,
        ["items", "entity", "as_of", "half_life_seconds", "max_age_seconds", "source_weights"],
    )
    entity = text(request["entity"])
    cutoff = stamp(request["as_of"])
    half = integer(request["half_life_seconds"], 1, 31 * 86400)
    max_age = integer(request["max_age_seconds"], 1, 365 * 86400)
    weights = request["source_weights"]
    obj(weights, [], weights)
    for origin, weight in weights.items():
        text(origin)
        num(weight, minimum=0, maximum=1)
    unique = {}
    ids = set()
    excluded = 0
    for r in rows(request["items"], maximum=5000, empty=True):
        obj(
            r,
            [
                "id",
                "entity",
                "origin",
                "story_key",
                "published_at",
                "available_at",
                "score",
                "confidence",
                "quote",
                "citation",
            ],
        )
        identity = text(r["id"])
        text(r["origin"])
        text(r["story_key"])
        text(r["quote"], 4000)
        text(r["citation"], 2048)
        published = stamp(r["published_at"])
        available = stamp(r["available_at"])
        score = float(num(r["score"], minimum=-1, maximum=1))
        confidence = float(num(r["confidence"], minimum=0, maximum=1))
        if identity in ids or available < published:
            raise ValueError("Duplicate sentiment ID or invalid time")
        ids.add(identity)
        if r["entity"] != entity or max(published, available) > cutoff:
            excluded += 1
            continue
        age = (
            datetime.fromisoformat(cutoff.replace("Z", "+00:00"))
            - datetime.fromisoformat(published.replace("Z", "+00:00"))
        ).total_seconds()
        if age > max_age:
            excluded += 1
            continue
        if r["origin"] not in weights:
            raise ValueError("Explicit source weight required")
        key = (r["origin"], r["story_key"])
        weight = float(num(weights[r["origin"]])) * confidence * math.exp(-math.log(2) * age / half)
        item = {
            **r,
            "effective_weight": weight,
            "numeric_score": score,
            "quote_sha256": digest(r["quote"].encode()),
        }
        if key in unique:
            previous = unique[key]
            if published != stamp(previous["published_at"]) or score != previous["numeric_score"]:
                raise ValueError("Conflicting duplicate story annotations")
            excluded += 1
            continue
        unique[key] = item
    items = list(unique.values())
    total = math.fsum(i["effective_weight"] for i in items)
    score = (
        None
        if total == 0
        else math.fsum(i["effective_weight"] * i["numeric_score"] for i in items) / total
    )
    origin_totals = {}
    for item in items:
        origin_totals[item["origin"]] = (
            origin_totals.get(item["origin"], 0) + item["effective_weight"]
        )
    return {
        "entity": entity,
        "score": score,
        "effective_weight": total,
        "independent_origins": len(origin_totals),
        "largest_origin_weight_share": None if total == 0 else max(origin_totals.values()) / total,
        "included": items,
        "excluded": excluded,
        "limitation": "scores/confidence/origin independence are supplied annotations; aggregation is not a validated sentiment or price prediction model",
    }
