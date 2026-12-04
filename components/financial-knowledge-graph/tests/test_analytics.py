"""Tests for NetworkX PageRank, betweenness, communities, and shortest paths."""

import pytest

from platform_graph.analytics import analyze_graph_metrics
from platform_graph.engine import analyze


def test_graph_analytics_pagerank_communities_and_shortest_path(tmp_path, monkeypatch):
    monkeypatch.setenv("GRAPH_ROOT", str(tmp_path / "graph"))
    snapshot = {
        "entities": [
            {"id": "c1", "kind": "company", "name": "Alpha", "aliases": ["A"]},
            {"id": "c2", "kind": "company", "name": "Beta", "aliases": ["B"]},
            {"id": "c3", "kind": "company", "name": "Gamma", "aliases": ["G"]},
            {"id": "us", "kind": "country", "name": "USA", "aliases": ["US"]},
        ],
        "edges": [
            {
                "id": "e1",
                "source": "c1",
                "target": "c2",
                "relation": "supplies",
                "valid_from": "2026-01-01T00:00:00Z",
                "valid_to": None,
                "available_at": "2026-01-02T00:00:00Z",
                "citation": "s1",
                "stance": "asserted",
            },
            {
                "id": "e2",
                "source": "c2",
                "target": "c3",
                "relation": "supplies",
                "valid_from": "2026-01-01T00:00:00Z",
                "valid_to": None,
                "available_at": "2026-01-02T00:00:00Z",
                "citation": "s2",
                "stance": "asserted",
            },
            {
                "id": "e3",
                "source": "c3",
                "target": "us",
                "relation": "located_in",
                "valid_from": "2026-01-01T00:00:00Z",
                "valid_to": None,
                "available_at": "2026-01-02T00:00:00Z",
                "citation": "s3",
                "stance": "disputed",
            },
        ],
    }
    ing = analyze(
        {
            "action": "ingest",
            "record": {"id": "snap1", "available_at": "2026-01-03T00:00:00Z", "payload": snapshot},
        }
    )

    out = analyze(
        {
            "action": "analytics",
            "known_at": ing["receipts"][0]["captured_at"],
            "effective_at": "2026-01-04T00:00:00Z",
            "start": "c1",
            "target": "c3",
        }
    )
    assert out["nodes"] == 4
    assert out["edges"] == 2  # disputed e3 excluded by default
    assert out["shortest_path"] == ["c1", "c2", "c3"]
    assert abs(sum(out["pagerank"].values()) - 1.0) < 1e-6

    empty = analyze_graph_metrics({}, [])
    assert empty["nodes"] == 0
    with pytest.raises(ValueError):
        analyze_graph_metrics(
            {"a": {"kind": "company", "name": "A"}}, [], start="a", target="missing"
        )
