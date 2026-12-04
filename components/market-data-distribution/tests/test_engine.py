import pytest

from platform_feed.engine import analyze


def publish(i, **extra):
    return {
        "id": "p" + str(i),
        "action": "publish",
        "epoch": "synthetic-1",
        "sequence": i,
        "changes": [{"side": "bids", "price_ticks": 99, "quantity_lots": i}],
        **extra,
    }


def test_snapshot_poll_chunking_gaps_and_epochs(example):
    analyze(example)
    analyze(publish(1))
    analyze(publish(2))
    r = analyze({"action": "poll", "epoch": "synthetic-1", "after_sequence": 0, "limit": 1})
    assert r["next_sequence"] == 1 and not r["caught_up"]
    assert analyze(publish(2))["duplicate"]
    assert analyze({"action": "poll", "epoch": "synthetic-1", "after_sequence": 2})["events"] == []
    assert analyze({"action": "poll", "epoch": "old", "after_sequence": 0})["resync_required"]
    with pytest.raises(ValueError):
        analyze(publish(4))
    with pytest.raises(ValueError):
        analyze({"action": "poll", "epoch": "synthetic-1", "after_sequence": 9})
    analyze(publish(3, changes=[{"side": "bids", "price_ticks": 99, "quantity_lots": 0}]))
    assert not analyze({"action": "snapshot"})["levels"]["bids"]
    with pytest.raises(ValueError):
        analyze({**example, "id": "same_epoch"})
    analyze({**example, "id": "new_epoch", "epoch": "synthetic-2"})
    assert analyze({"action": "snapshot"})["epoch"] == "synthetic-2"


def test_retention_backpressure_and_bad_levels(example):
    with pytest.raises(ValueError):
        analyze(publish(1))
    analyze(example)
    for changes in [
        [{"side": "wrong", "price_ticks": 1, "quantity_lots": 1}],
        [{"side": "bids", "price_ticks": 1, "quantity_lots": 1}] * 2,
    ]:
        with pytest.raises(ValueError):
            analyze(publish(1, changes=changes))
    for i in range(1, 1002):
        analyze(publish(i))
    assert analyze({"action": "poll", "epoch": "synthetic-1", "after_sequence": 0})[
        "resync_required"
    ]
