"""Tests for TF-IDF semantic claim matching and syndication deduplication clustering."""

from platform_verification.engine import analyze


def test_semantic_verification_and_syndication_dedup():
    res = analyze(
        {
            "mode": "semantic",
            "known_at": "2026-12-04T12:00:00Z",
            "minimum_origins": 2,
            "syndication_threshold": 0.85,
            "similarity_threshold": 0.10,
            "claims": [
                {
                    "id": "c1",
                    "entity": "Acme",
                    "metric": "revenue",
                    "period": "Q3",
                    "unit": "USD",
                    "value": "120",
                    "statement": "Acme Q3 revenue reached 120 million USD",
                }
            ],
            "sources": [
                {
                    "id": "s1",
                    "origin": "wire_a",
                    "url": "https://a.example/1",
                    "available_at": "2026-12-04T10:00:00Z",
                    "body": "Acme reported Q3 revenue of 120 million USD on strong demand.",
                },
                {
                    "id": "s2",
                    "origin": "reprint_b",
                    "url": "https://b.example/1",
                    "available_at": "2026-12-04T10:05:00Z",
                    "body": "Acme reported Q3 revenue of 120 million USD on strong demand.",
                },
                {
                    "id": "s3",
                    "origin": "independent_c",
                    "url": "https://c.example/1",
                    "available_at": "2026-12-04T10:10:00Z",
                    "body": "Regulatory filing confirms Acme Q3 revenue totaled 120 million USD.",
                },
            ],
        }
    )
    # s1 and s2 share a syndicated cluster; s3 is a second independent cluster -> 2 clusters!
    assert res["source_clusters"]["s1"] == res["source_clusters"]["s2"]
    assert res["source_clusters"]["s3"] != res["source_clusters"]["s1"]
    claim_res = res["claims"][0]
    assert claim_res["independent_supporting_clusters"] == 2
    assert claim_res["status"] == "corroborated_independent_clusters"
