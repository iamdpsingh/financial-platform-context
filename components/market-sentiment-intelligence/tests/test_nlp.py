"""Tests for TF-IDF + LogisticRegression financial sentiment classifier and time decay."""

import pytest

from platform_sentiment.engine import analyze
from platform_sentiment.nlp import train_sentiment_model


def test_sentiment_classifier_and_decayed_aggregation():
    scored = analyze(
        {
            "mode": "score_texts",
            "texts": [
                "Strong revenue growth and record profit margin expansion",
                "Operating loss widened amid weak demand and liquidity deterioration",
            ],
        }
    )
    preds = scored["predictions"]
    assert preds[0]["score"] > preds[1]["score"]
    assert preds[0]["label"] == "positive"
    assert preds[1]["label"] == "negative"

    agg = analyze(
        {
            "mode": "classify_and_aggregate",
            "entity": "AAPL",
            "as_of": "2026-12-04T12:00:00Z",
            "half_life_seconds": 3600,
            "max_age_seconds": 86400,
            "source_weights": {"reuters": "1.0", "blog": "0.5"},
            "items": [
                {
                    "id": "n1",
                    "entity": "AAPL",
                    "origin": "reuters",
                    "published_at": "2026-12-04T12:00:00Z",
                    "available_at": "2026-12-04T12:00:00Z",
                    "quote": "Strong revenue growth beats expectations with higher margin",
                },
                {
                    "id": "n2",
                    "entity": "MSFT",
                    "origin": "blog",
                    "published_at": "2026-12-04T12:00:00Z",
                    "available_at": "2026-12-04T12:00:00Z",
                    "quote": "Weak sales",
                },
            ],
        }
    )
    assert agg["score"] is not None and agg["score"] > 0
    assert agg["excluded"] == 1

    with pytest.raises(ValueError):
        train_sentiment_model([("only one", 1)])
