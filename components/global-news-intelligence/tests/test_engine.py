import copy

import pytest

from platform_news.engine import analyze, normalized_url


def query(**kw):
    return {"action": "as-of", "known_at": "2099-01-01T00:00:00Z", **kw}


def test_corrections_syndication_tags_entity_and_capture(example):
    capture = analyze(example)["receipts"][0]["captured_at"]
    dup = copy.deepcopy(example["records"][0])
    dup["id"] = "syndicated"
    dup["payload"]["story_id"] = "copy"
    dup["payload"]["url"] = "https://example.invalid/copy"
    analyze({"action": "ingest", "records": [dup]})
    result = analyze(query(entity="SYN"))
    assert (
        len(result["stories"]) == 1
        and len(result["stories"][0]["citations"]) == 2
        and result["stories"][0]["tags"] == ["earnings"]
    )
    revised = copy.deepcopy(example["records"][0])
    revised["id"] = "corrected"
    revised["available_at"] = "2026-03-01T00:00:00Z"
    revised["payload"].update(
        revision="v2", body="The port supply was disrupted.", headline="Port supply"
    )
    analyze({"action": "ingest", "records": [revised]})
    assert (
        len(analyze(query())["stories"]) == 2
        and len(analyze(query(known_at=capture))["stories"]) == 1
    )
    assert not analyze(query(entity="OTHER"))["stories"]
    assert "utm_" not in normalized_url("https://EXAMPLE.invalid/a?b=2&utm_source=x&a=1#fragment")
    for url in ["file:///private", "https://user:pass@example.invalid/x"]:
        with pytest.raises(ValueError):
            normalized_url(url)


@pytest.mark.parametrize(
    "field,value", [("language", "fr"), ("body", ""), ("published_at", "2030-01-01T00:00:00Z")]
)
def test_bad_story(example, field, value):
    example["records"][0]["payload"][field] = value
    with pytest.raises(ValueError):
        analyze(example)


def test_ambiguous_correction_and_bad_action(example):
    analyze(example)
    r = copy.deepcopy(example["records"][0])
    r["id"] = "other"
    analyze({"action": "ingest", "records": [r]})
    with pytest.raises(ValueError):
        analyze(query())
    with pytest.raises(ValueError):
        analyze({"action": "bad"})
