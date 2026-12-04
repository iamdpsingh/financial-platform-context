import copy
from dataclasses import asdict

import pytest

from platform_market_maker.engine import (
    ACTIONS,
    Config,
    Market,
    Risk,
    config_from,
    digest,
    episode,
    evaluate,
    greedy,
    load_artifact,
    train,
    update,
)


@pytest.fixture(scope="module")
def artifact():
    return train(Config(horizon=25), episodes=60, seed=20, validation_seeds=[2000, 2001])


def test_q_update_independent_expected_values():
    q = [[1.0, 4.0], [2.0, 8.0]]
    update(q, 0, 0, 3, 1, False, 0.5, 0.9)
    assert q[0][0] == pytest.approx(5.6)
    update(q, 0, 0, -2, 1, True, 1.0, 0.9)
    assert q[0][0] == -2
    assert greedy([0] * len(ACTIONS)) == 0


def test_actual_training_reproducible_and_frozen(artifact):
    same = train(Config(horizon=25), episodes=60, seed=20, validation_seeds=[2000, 2001])
    assert artifact == same
    assert artifact["training_steps"] == 1500
    assert artifact["visited_state_actions"] > 20
    assert any(v != 0 for row in artifact["q"] for v in row)
    before = copy.deepcopy(artifact)
    report = evaluate(artifact, [3000, 3001, 3002], trace=True)
    assert artifact == before and report["training_disabled"] is True
    assert len(report["episodes"]) == 3
    assert len(report["first_episode"]["trace"]) == 25
    assert report["artifact_sha256"] == artifact["sha256"]


def test_ledger_against_independent_trace(artifact):
    c = config_from(artifact["config"])
    result = evaluate(artifact, [4000, 4001], trace=True)["first_episode"]
    cash, inventory = c.initial_cash, 0
    for event in result["trace"]:
        for fill in event["fills"]:
            delta = 1 if fill["side"] == "buy" else -1
            cash -= delta * fill["price_ticks"] + c.fee_ticks
            inventory += delta
            assert abs(inventory) <= c.inventory_limit
        cash -= event["liquidation_cost_ticks"]
        if event["time"] == c.horizon:
            cash += inventory * event["mid_after"]
            inventory = 0
        assert (cash, inventory) == (event["cash_ticks"], event["inventory"])
        assert event["equity_ticks"] == cash + inventory * event["mid_after"]
    assert result["inventory"] == 0 and result["pnl_ticks"] == cash - c.initial_cash


def test_exogenous_path_independent_of_actions():
    a, b = Market(Config(horizon=20), 1), Market(Config(horizon=20), 1)
    for _ in range(20):
        a.step(0)
        b.step(6)
        assert a.mid == b.mid
    assert b.result()["pnl_ticks"] == b.fills == 0
    with pytest.raises(ValueError, match="finished"):
        a.step(0)


def test_fee_and_terminal_liquidation_independent_arithmetic():
    c = Config(horizon=5, liquidity=1, toxicity=1, fee_ticks=1, liquidation_cost_ticks=2)
    market = Market(c, 2)
    cash, inventory = c.initial_cash, 0
    for _ in range(5):
        market.step(5)
        for f in market.last["fills"]:
            cash -= f["price_ticks"] + 1
            inventory += 1
    assert inventory > 0
    cash += inventory * market.mid - inventory * 3
    assert market.cash == cash and market.inventory == 0
    assert market.result()["cost_ticks"] == inventory * 4


def test_risk_controls_do_not_depend_on_policy():
    c = Config()
    assert Risk.permit(c, 0, 10000, "buy", 1000, False)
    assert not Risk.permit(c, 4, 10000, "buy", 1000, False)
    assert not Risk.permit(c, -4, 10000, "sell", 1000, False)
    assert not Risk.permit(c, 0, 1, "buy", 1000, False)
    assert not Risk.permit(c, 0, 10000, "sell", 1000, True)
    assert not Risk.permit(Config(max_notional=1), 0, 10000, "buy", 1000, False)


def test_stop_latched_and_no_further_fills():
    m = Market(Config(horizon=100, stop_loss_ticks=1, drift=-1, liquidity=1, toxicity=1), 5)
    while not m.stopped and m.time < 100:
        m.step(5)
    assert m.stopped
    fills = m.fills
    while m.time < 100:
        m.step(0)
        assert m.stopped and m.fills == fills


@pytest.mark.parametrize(
    "options",
    [
        {"horizon": True},
        {"inventory_limit": 0},
        {"initial_mid": 99},
        {"initial_cash": -1},
        {"fee_ticks": -1},
        {"liquidation_cost_ticks": 11},
        {"max_notional": 0},
        {"stop_loss_ticks": 0},
        {"drift": 2},
        {"inventory_penalty": float("nan")},
        {"liquidity": 2},
        {"toxicity": "0.1"},
    ],
)
def test_bad_configuration(options):
    with pytest.raises(ValueError):
        Config(**options)


def test_unknown_config_and_baseline():
    for bad in [[], {"unknown": 1}]:
        with pytest.raises(ValueError):
            config_from(bad)
    with pytest.raises(ValueError):
        episode(Config(), 1, baseline="unknown")
    with pytest.raises(ValueError):
        Market(Config(), 1).step(True)


@pytest.mark.parametrize(
    "options",
    [
        {"episodes": 1},
        {"episodes": 2000},
        {"seed": -1},
        {"alpha": 0},
        {"gamma": 2},
        {"validation_seeds": [10, 11]},
        {"validation_seeds": [1, 1]},
        {"validation_seeds": [1]},
        {"validation_seeds": [True, 2]},
    ],
)
def test_bad_training(options):
    with pytest.raises(ValueError):
        train(Config(horizon=500), **options)


@pytest.mark.parametrize("values", [[20, 3000], [2000, 3000], [1, 1], [True, 1], [1], "bad"])
def test_invalid_evaluation_splits(artifact, values):
    with pytest.raises(ValueError):
        evaluate(artifact, values)


def test_stress_and_invalid_eval_options(artifact):
    report = evaluate(
        artifact, [5000, 5001], scenario={"drift": -1, "liquidity": 0.1, "toxicity": 1}
    )
    assert report["scenario"]["drift"] == -1
    assert report["config"]["drift"] == -1
    for options in [{"trace": 1}, {"scenario": {"horizon": 5}}, {"scenario": []}]:
        with pytest.raises(ValueError):
            evaluate(artifact, [5000, 5001], **options)


@pytest.mark.parametrize(
    "mutation",
    [
        lambda x: x.update(version=2),
        lambda x: x.update(q=[]),
        lambda x: x["q"][0].pop(),
        lambda x: x["q"][0].__setitem__(0, 1e20),
        lambda x: x.update(training_seeds=[]),
        lambda x: x.update(training_seeds=[20, 20]),
        lambda x: x.update(validation_seeds=[20, 21]),
        lambda x: x.update(training_steps=1),
        lambda x: x.update(visited_state_actions=0),
    ],
)
def test_invalid_models_even_with_new_checksum(artifact, mutation):
    value = copy.deepcopy(artifact)
    mutation(value)
    value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    with pytest.raises(ValueError):
        load_artifact(value)


def test_tampering_and_invalid_schema(artifact):
    value = copy.deepcopy(artifact)
    value["q"][0][0] += 1
    with pytest.raises(ValueError, match="integrity"):
        load_artifact(value)
    for value in [{}, [], {**artifact, "extra": 1}]:
        with pytest.raises(ValueError):
            load_artifact(value)
    assert asdict(Config()) == artifact["config"] | {"horizon": 100}


def test_malformed_nested_seeds_reject_cleanly(artifact):
    with pytest.raises(ValueError):
        evaluate(artifact, [[], []])
    value = copy.deepcopy(artifact)
    value["version"] = True
    value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    with pytest.raises(ValueError):
        load_artifact(value)
