"""TF-IDF semantic claim matching, syndication deduplication clustering, and numeric cross-checks."""

import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .common import digest, integer, num, stamp, text

NUM_RE = re.compile(r"(?<![\w.])[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?(?![\w.])")


def cluster_syndicated_sources(sources: list[dict], *, threshold: float = 0.85) -> dict[str, int]:
    """Group near-duplicate wire/syndicated articles into independent content clusters."""
    if not sources:
        return {}
    if len(sources) == 1:
        return {sources[0]["id"]: 0}
    vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    mat = vec.fit_transform([s["body"] for s in sources])
    sim = cosine_similarity(mat)
    clusters: dict[str, int] = {}
    next_cid = 0
    for i, src in enumerate(sources):
        if src["id"] in clusters:
            continue
        clusters[src["id"]] = next_cid
        for j in range(i + 1, len(sources)):
            if sources[j]["id"] not in clusters and sim[i, j] >= threshold:
                clusters[sources[j]["id"]] = next_cid
        next_cid += 1
    return clusters


def semantic_verify_claims(request: dict) -> dict:
    """Match claims to available sources via TF-IDF similarity and deduplicate syndicated clusters."""
    known = stamp(request["known_at"])
    minimum = integer(request.get("minimum_origins", 2), 1, 20)
    sim_threshold = float(request.get("similarity_threshold", 0.15))
    synd_threshold = float(request.get("syndication_threshold", 0.85))

    eligible_sources = []
    for src in request["sources"]:
        text(src["id"])
        text(src["origin"])
        if stamp(src["available_at"]) <= known:
            eligible_sources.append(src)

    clusters = cluster_syndicated_sources(eligible_sources, threshold=synd_threshold)
    if eligible_sources:
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        src_mat = vec.fit_transform([s["body"] for s in eligible_sources])
    else:
        vec, src_mat = None, None

    results = []
    for claim in request["claims"]:
        claim_val = num(claim["value"])
        query = (
            claim.get("statement")
            or f"{claim['entity']} {claim['metric']} {claim['period']} {claim['unit']}"
        )
        matches = []
        supporting_clusters = set()
        contradicting_clusters = set()
        if vec is not None and src_mat is not None:
            q_vec = vec.transform([query])
            sims = np.asarray(cosine_similarity(q_vec, src_mat)).ravel()
            for idx in np.argsort(sims)[::-1]:
                score = float(sims[idx])
                if score < sim_threshold:
                    continue
                src = eligible_sources[idx]
                extracted_nums = [num(m.group()) for m in NUM_RE.finditer(src["body"])]
                supports = claim_val in extracted_nums
                contradicts = bool(extracted_nums) and not supports
                cid = clusters[src["id"]]
                if supports:
                    supporting_clusters.add(cid)
                elif contradicts:
                    contradicting_clusters.add(cid)
                matches.append(
                    {
                        "source_id": src["id"],
                        "origin": src["origin"],
                        "cluster_id": cid,
                        "similarity": score,
                        "body_sha256": digest(src["body"].encode()),
                        "supports_numeric_value": supports,
                        "contradicts_numeric_value": contradicts,
                    }
                )
        status = (
            "disputed"
            if supporting_clusters and contradicting_clusters
            else "contradicted"
            if contradicting_clusters
            else "corroborated_independent_clusters"
            if len(supporting_clusters) >= minimum
            else "unresolved"
        )
        results.append(
            {
                "claim": claim,
                "status": status,
                "independent_supporting_clusters": len(supporting_clusters),
                "independent_contradicting_clusters": len(contradicting_clusters),
                "matches": matches,
            }
        )
    return {
        "mode": "semantic",
        "source_clusters": clusters,
        "claims": results,
    }
