import copy

import pytest

from platform_geopolitics.engine import analyze


def query(**kw):
    return {"action": "as-of", "known_at": "2099-01-01T00:00:00Z", **kw}


def test_disputed_sources_chronology_and_country(example):
    receipt = analyze(example)["receipts"][0]
    assert analyze(query())["events"][0]["status"] == "reported"
    second = copy.deepcopy(example["records"][0])
    second["id"] = "disputed"
    second["payload"].update(stance="disputes", source_group="agency2")
    analyze({"action": "ingest", "records": [second]})
    event = analyze(query())["events"][0]
    assert (
        event["status"] == "disputed"
        and event["independent_supporting_groups"] == 1
        and len(event["assertions"]) == 2
    )
    assert analyze(query(known_at=receipt["captured_at"]))["events"][0]["status"] == "reported"
    assert not analyze(query(country="BB"))["events"]


@pytest.mark.parametrize("mutation", ["kind", "time", "duplicate", "unknown"])
def test_bad_event(example, mutation):
    p = example["records"][0]["payload"]
    if mutation == "kind":
        p["kind"] = "prediction"
    elif mutation == "time":
        p["occurred_at"] = "2030-01-01T00:00:00Z"
    elif mutation == "duplicate":
        p["actors"] *= 2
    else:
        p["stance"] = "verified_truth"
    with pytest.raises(ValueError):
        analyze(example)


def test_uncertain_and_identity_conflict(example):
    example["records"][0]["payload"]["stance"] = "uncertain"
    analyze(example)
    assert analyze(query())["events"][0]["status"] == "unresolved"
    other = copy.deepcopy(example["records"][0])
    other["id"] = "other"
    other["payload"]["kind"] = "conflict"
    analyze({"action": "ingest", "records": [other]})
    with pytest.raises(ValueError):
        analyze(query())
    with pytest.raises(ValueError):
        analyze({"action": "bad"})
