import copy
from datetime import UTC, datetime, timedelta

import pytest

from platform_market_maker.cli import run
from platform_market_maker.engine import ACTIONS, Config, digest, train
from platform_market_maker.protocol import assess, load_selection, select
from platform_market_maker.replay import replay, timestamp, validate_dataset


def signed(value):
    value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    return value


@pytest.fixture(scope="module")
def selection():
    return select(
        Config(horizon=5),
        [
            {"episodes": 4, "seed": 10, "alpha": 0.1, "gamma": 0},
            {"episodes": 4, "seed": 20, "alpha": 0.1, "gamma": 0.9},
        ],
        [100, 101],
        digest([500, 501]),
    )


@pytest.fixture(scope="module")
def model():
    value = train(Config(horizon=10), episodes=4)
    value["q"] = [[0.0] * len(ACTIONS) for _ in value["q"]]
    for row in value["q"]:
        row[5] = 1  # Explicit deterministic test policy for independent queue/ledger expectations.
    return signed(value)


def dataset():
    start = datetime(2020, 1, 1, tzinfo=UTC)
    return {
        "schema": "market-events-v1",
        "source": {
            "id": "original-fixture",
            "kind": "synthetic",
            "rights": "MIT original fixture",
            "tick_value": "0.01",
        },
        "split": {"train_end": 2, "validation_end": 4},
        "events": [
            {
                "sequence": i,
                "event_at": (start + timedelta(seconds=i)).isoformat(),
                "available_at": (start + timedelta(seconds=i, milliseconds=10)).isoformat(),
                "bid": 999,
                "ask": 1001,
                "bid_size": 2,
                "ask_size": 2,
                "aggressor": "sell",
                "trade_price": 999,
                "trade_quantity": 2 if i == 7 else 1,
            }
            for i in range(10)
        ],
    }


def test_selection_record_and_final_commitment(selection):
    assert len(selection["trials"]) == 2
    best = max(range(2), key=lambda i: selection["trials"][i]["validation"]["learned"])
    assert selection["selected_index"] == best
    frozen = copy.deepcopy(selection)
    result = assess(selection, [500, 501])
    gate = result["quality_gate"]
    assert gate["approved"] == (gate["lower_bound"] >= 0 and gate["stopped_fraction"] <= 0.1)
    assert gate["live_routing_allowed"] is False
    assert selection == frozen
    with pytest.raises(ValueError, match="commitment"):
        assess(selection, [502, 503])
    rejected = copy.deepcopy(selection)
    rejected["min_lower_bound"] = 100000
    assert not assess(signed(rejected), [500, 501])["quality_gate"]["approved"]


def test_all_trial_seed_reuse_rejects(selection):
    changed = copy.deepcopy(selection)
    changed["final_seed_sha256"] = digest([11, 501])
    with pytest.raises(ValueError, match="search trial"):
        assess(signed(changed), [11, 501])
    changed["final_seed_sha256"] = digest([100, 501])
    with pytest.raises(ValueError, match="overlap"):
        assess(signed(changed), [100, 501])


@pytest.mark.parametrize(
    "arguments",
    [
        {"trials": []},
        {"trials": [{}]},
        {"trials": [{"episodes": 2000, "seed": 0, "alpha": 1, "gamma": 0}]},
        {"validation_seeds": [10, 11]},
        {"validation_seeds": [1, 1]},
        {"final_seed_sha256": "bad"},
        {"min_lower_bound": float("nan")},
        {"max_stopped_fraction": 2},
    ],
)
def test_invalid_selection_inputs(arguments):
    base = {
        "trials": [{"episodes": 4, "seed": 10, "alpha": 0.1, "gamma": 0.5}],
        "validation_seeds": [100, 101],
        "final_seed_sha256": digest([500, 501]),
    }
    base.update(arguments)
    with pytest.raises(ValueError):
        select(Config(horizon=500), **base)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda x: x.update(version=2),
        lambda x: x.update(config={}),
        lambda x: x.update(selection_metric="test_score"),
        lambda x: x.update(validation_seeds=[200, 201]),
        lambda x: x.update(trials=[]),
        lambda x: x.update(selected_index=10),
        lambda x: x["trials"][0].update(index=99),
        lambda x: x["trials"][0].update(parameters={}),
        lambda x: x.update(final_seed_sha256="bad"),
    ],
)
def test_invalid_selection_provenance(selection, mutate):
    value = copy.deepcopy(selection)
    mutate(value)
    with pytest.raises((ValueError, KeyError)):
        load_selection(signed(value))
    with pytest.raises(ValueError):
        load_selection({**selection, "sha256": "bad"})


def test_queue_latency_and_independent_cash_reference(model):
    report = replay(model, dataset(), latency_events=0, quote_lifetime_events=100, trace=True)
    result = report["policies"]["learned"]
    fills = [(r["sequence"], f) for r in result["trace"] for f in r["fills"]]
    assert fills == [(7, {"side": "buy", "price_ticks": 999, "quantity": 1})]
    cash, inventory = 100000, 0
    for event in result["trace"]:
        for fill in event["fills"]:
            cash -= fill["price_ticks"]
            inventory += 1
        assert (cash, inventory) == (event["cash_ticks"], event["inventory"])
    assert result["settlement"] == {
        "cash_before": 99001,
        "inventory_before": 1,
        "price_ticks": 999,
        "cost_ticks": 1,
        "cash_after": 99999,
        "inventory_after": 0,
    }
    assert result["pnl_ticks"] == -1 and result["objective"] == pytest.approx(-1.09)
    delayed = replay(model, dataset(), latency_events=2, quote_lifetime_events=100)
    assert delayed["policies"]["learned"]["fills"] == 0
    assert (
        report["start_sequence"] == 4
        and report["end_sequence_exclusive"] == 10
        and report["training_disabled"]
    )


def test_replay_no_future_action_leakage_and_other_partitions(model):
    first = dataset()
    changed = copy.deepcopy(first)
    for row in changed["events"][8:]:
        row.update(bid=900, ask=902, trade_price=900)
    a, b = replay(model, first, trace=True), replay(model, changed, trace=True)
    assert a["policies"]["learned"]["trace"][:4] == b["policies"]["learned"]["trace"][:4]
    for part in ["train", "validation"]:
        report = replay(model, first, partition=part)
        assert report["partition"] == part


def test_post_only_and_external_risk_rejection(model):
    data = dataset()
    data["events"][5].update(bid=996, ask=998)
    assert replay(model, data, latency_events=0)["policies"]["learned"]["post_only_rejections"] > 0
    value = copy.deepcopy(model)
    value["config"]["max_notional"] = 1
    assert (
        replay(signed(value), dataset(), latency_events=0)["policies"]["learned"]["risk_rejections"]
        > 0
    )
    value["config"]["max_notional"] = 10000
    value["config"]["stop_loss_ticks"] = 1
    data = dataset()
    data["events"][8].update(bid=800, ask=802, trade_price=800)
    result = replay(signed(value), data, latency_events=0, trace=True)["policies"]["learned"]
    assert result["risk_stopped"] and not result["trace"][-1]["fills"]


@pytest.mark.parametrize(
    "mutate",
    [
        lambda x: x.update(schema="bad"),
        lambda x: x.update(source={}),
        lambda x: x["source"].update(kind="unknown"),
        lambda x: x["source"].update(rights=""),
        lambda x: x["source"].update(tick_value="NaN"),
        lambda x: x["source"].update(tick_value="bad"),
        lambda x: x.update(events=[]),
        lambda x: x.update(split={}),
        lambda x: x["events"][0].pop("bid"),
        lambda x: x["events"][0].update(sequence=1),
        lambda x: x["events"][0].update(available_at="2020-01-01"),
        lambda x: x["events"][0].update(available_at="2019-01-01T00:00:00+00:00"),
        lambda x: x["events"][1].update(available_at="2020-01-01T00:00:00+00:00"),
        lambda x: x["events"][0].update(bid=1001),
        lambda x: x["events"][0].update(aggressor="none"),
    ],
)
def test_bad_replay_data(mutate):
    value = dataset()
    mutate(value)
    with pytest.raises(ValueError):
        validate_dataset(value)


def test_replay_options_and_cli(selection, model):
    for options in [
        {"trace": 1},
        {"partition": "future"},
        {"latency_events": True},
        {"queue_ahead": -1},
    ]:
        with pytest.raises(ValueError):
            replay(model, dataset(), **options)
    for value in [None, "x" * 65, "2020-01-01"]:
        with pytest.raises(ValueError):
            timestamp(value)
    assert (
        run({"action": "assess", "selection": selection, "final_seeds": [500, 501]})[
            "quality_gate"
        ]["live_routing_allowed"]
        is False
    )
    assert run({"action": "replay", "artifact": model, "dataset": dataset()})["training_disabled"]
    result = run(
        {
            "action": "select",
            "config": {"horizon": 5},
            "trials": [{"episodes": 2, "seed": 10, "alpha": 0.1, "gamma": 0}],
            "validation_seeds": [100, 101],
            "final_seed_sha256": digest([500, 501]),
        }
    )
    assert result["selected_index"] == 0
    for action in ["select", "replay", "assess"]:
        with pytest.raises(ValueError):
            run({"action": action, "extra": 1})


def test_committed_selected_policy_matches_frozen_failed_assessment():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    selected = json.loads((root / "docs/selected-policy.json").read_text())
    report = json.loads((root / "docs/release-evaluation.json").read_text())
    load_selection(selected)
    assert report["selection_sha256"] == selected["sha256"]
    assert (
        digest(report["normal"]["evaluation"]["evaluation_seeds"]) == selected["final_seed_sha256"]
    )
    gate = report["normal"]["quality_gate"]
    assert not gate["approved"] and gate["lower_bound"] < gate["minimum_lower_bound"]
