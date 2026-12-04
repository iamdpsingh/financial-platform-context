import copy

import pytest

from platform_graph.engine import analyze


def query(**kw):
    return {
        "action": "query",
        "known_at": "2099-01-01T00:00:00Z",
        "effective_at": "2026-06-01T00:00:00Z",
        **kw,
    }


def test_alias_collision_paths_validity_restart(example):
    receipt = analyze(example)["receipts"][0]
    r = analyze(query(alias=" shared ", start="A", target="C"))
    assert (
        r["resolution"] == "ambiguous"
        and r["matches"] == ["A", "B"]
        and [e["id"] for e in r["paths"][0]] == ["ab", "bc"]
    )
    assert (
        analyze(query(alias="A"))["resolution"] == "resolved"
        and analyze(query(alias="missing"))["resolution"] == "unresolved"
    )
    assert not analyze(query(known_at="2026-01-02T00:00:00Z"))["entities"]
    revised = copy.deepcopy(example["record"])
    revised["id"] = "graph2"
    revised["available_at"] = "2026-03-01T00:00:00Z"
    revised["payload"]["edges"][0]["valid_to"] = "2026-04-01T00:00:00Z"
    analyze({"action": "ingest", "record": revised})
    assert not analyze(query(start="A", target="C"))["paths"]
    assert analyze(query(known_at=receipt["captured_at"], start="A", target="C"))["paths"]
    assert not analyze(query(relations=["owns"]))["edges"]


@pytest.mark.parametrize(
    "mutation", ["entity", "type", "edge", "relation", "endpoint", "interval", "stance"]
)
def test_bad_graph_contract(example, mutation):
    snapshot = example["record"]["payload"]
    if mutation == "entity":
        snapshot["entities"] *= 2
    elif mutation == "type":
        snapshot["entities"][0]["kind"] = "unknown"
    elif mutation == "edge":
        snapshot["edges"] *= 2
    elif mutation == "relation":
        snapshot["edges"][0]["relation"] = "guessed"
    elif mutation == "endpoint":
        snapshot["edges"][0]["target"] = "unknown"
    elif mutation == "interval":
        snapshot["edges"][0]["valid_to"] = "2025-01-01T00:00:00Z"
    else:
        snapshot["edges"][0]["stance"] = "fact"
    with pytest.raises(ValueError):
        analyze(example)


def test_cycles_filters_ambiguous_snapshot_and_unknown_endpoint(example):
    p = example["record"]["payload"]
    p["edges"].append(
        {**p["edges"][0], "id": "ca", "source": "C", "target": "A", "stance": "disputed"}
    )
    analyze(example)
    assert len(analyze(query(start="A", target="C", max_depth=6))["paths"]) == 1
    with pytest.raises(ValueError):
        analyze(query(relations=["unknown"]))
    with pytest.raises(ValueError):
        analyze(query(start="unknown", target="C"))
    other = copy.deepcopy(example["record"])
    other["id"] = "ambiguous"
    analyze({"action": "ingest", "record": other})
    with pytest.raises(ValueError):
        analyze(query())
    with pytest.raises(ValueError):
        analyze({"action": "bad"})
