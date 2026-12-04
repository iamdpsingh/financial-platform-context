"""TF-IDF + LogisticRegression financial sentiment classifier with time-decayed aggregation."""

import math
from datetime import datetime

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from .common import digest, integer, num, stamp, text

DEFAULT_CORPUS: list[tuple[str, int]] = [
    ("strong revenue growth beats expectations and raises full year guidance", 1),
    ("record operating profit margin expansion and resilient cash flow", 1),
    ("upgraded outlook on accelerating enterprise demand and share buyback", 1),
    ("robust quarterly earnings surpass consensus with solid balance sheet", 1),
    ("positive free cash flow and expanding market share across core segments", 1),
    ("dividend increase supported by higher net income and lower debt", 1),
    ("revenue declined sharply amid weak demand and margin compression", -1),
    ("missed earnings estimates and cut full year guidance due to headwinds", -1),
    ("rising credit losses default risk and liquidity deterioration", -1),
    ("supply chain disruption regulatory fine and restructuring charges", -1),
    ("operating loss widened with deteriorating cash flow and high leverage", -1),
    ("downgrade warning on slowing sales and uncertain macro outlook", -1),
]


def train_sentiment_model(
    examples: list[tuple[str, int]] | None = None,
) -> tuple[TfidfVectorizer, LogisticRegression]:
    """Fit a deterministic TF-IDF + LogisticRegression financial polarity classifier."""
    data = examples if examples is not None else DEFAULT_CORPUS
    if len(data) < 6 or len({lbl for _, lbl in data}) < 2:
        raise ValueError("Training corpus requires >= 6 examples across >= 2 classes")
    texts = [t for t, _ in data]
    labels = [1 if int(lbl) > 0 else -1 for _, lbl in data]
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
    x_mat = vec.fit_transform(texts)
    clf = LogisticRegression(C=2.0, max_iter=500, random_state=42)
    clf.fit(x_mat, labels)
    return vec, clf


def score_texts(
    texts: list[str],
    *,
    examples: list[tuple[str, int]] | None = None,
) -> list[dict]:
    """Score raw financial sentences into signed polarity [-1, 1] and calibrated confidence."""
    if not texts:
        return []
    vec, clf = train_sentiment_model(examples)
    probs = clf.predict_proba(vec.transform(texts))
    classes = list(clf.classes_)
    pos_idx = classes.index(1)
    neg_idx = classes.index(-1)
    out = []
    for txt, row in zip(texts, probs, strict=True):
        p_pos = float(row[pos_idx])
        p_neg = float(row[neg_idx])
        signed = float(np.clip(p_pos - p_neg, -1.0, 1.0))
        conf = float(max(p_pos, p_neg))
        label = "positive" if signed > 0.15 else "negative" if signed < -0.15 else "neutral"
        out.append({"text": txt, "score": signed, "confidence": conf, "label": label})
    return out


def classify_and_aggregate(request: dict) -> dict:
    """Classify unannotated news/transcript quotes and aggregate with exponential time decay."""
    entity = text(request["entity"])
    cutoff = stamp(request["as_of"])
    half = integer(request["half_life_seconds"], 1, 31 * 86400)
    max_age = integer(request["max_age_seconds"], 1, 365 * 86400)
    weights = request["source_weights"]
    train_examples = (
        [(e["text"], int(e["label"])) for e in request["training_examples"]]
        if "training_examples" in request
        else None
    )

    items = request["items"]
    eligible = []
    excluded = 0
    for item in items:
        published = stamp(item["published_at"])
        available = stamp(item["available_at"])
        if item["entity"] != entity or max(published, available) > cutoff:
            excluded += 1
            continue
        age = (
            datetime.fromisoformat(cutoff.replace("Z", "+00:00"))
            - datetime.fromisoformat(published.replace("Z", "+00:00"))
        ).total_seconds()
        if age < 0 or age > max_age:
            excluded += 1
            continue
        if item["origin"] not in weights:
            raise ValueError("Explicit source weight required")
        eligible.append((item, age))

    scored = score_texts([it["quote"] for it, _ in eligible], examples=train_examples)
    included = []
    origin_totals: dict[str, float] = {}
    for (item, age), pred in zip(eligible, scored, strict=True):
        src_w = float(num(weights[item["origin"]], minimum=0, maximum=1))
        eff_w = src_w * pred["confidence"] * math.exp(-math.log(2.0) * age / half)
        origin_totals[item["origin"]] = origin_totals.get(item["origin"], 0.0) + eff_w
        included.append(
            {
                "id": item["id"],
                "origin": item["origin"],
                "quote": item["quote"],
                "quote_sha256": digest(item["quote"].encode()),
                "predicted_score": pred["score"],
                "confidence": pred["confidence"],
                "label": pred["label"],
                "effective_weight": eff_w,
            }
        )

    total_w = math.fsum(x["effective_weight"] for x in included)
    agg_score = (
        None
        if total_w == 0.0
        else math.fsum(x["effective_weight"] * x["predicted_score"] for x in included) / total_w
    )
    return {
        "mode": "classify_and_aggregate",
        "entity": entity,
        "score": agg_score,
        "effective_weight": total_w,
        "independent_origins": len(origin_totals),
        "included": included,
        "excluded": excluded,
    }
