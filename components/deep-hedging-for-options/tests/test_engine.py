import copy
import math
from dataclasses import asdict

import numpy as np
import pytest

from platform_deep_hedging.engine import (
    assess,
    comparison,
    evaluate,
    evaluate_paths,
    expected_shortfall,
    load_artifact,
    read_weights,
    train,
    weights_to_json,
)
from platform_deep_hedging.market import (
    Config,
    check_paths,
    config_from,
    digest,
    paths,
    premium,
    price_delta,
)
from platform_deep_hedging.network import Risk, initialize, rollout


@pytest.fixture(scope="module")
def artifact():
    return train(
        Config(steps=8, hidden=6),
        epochs=30,
        batch_size=32,
        validation_seeds=[900000, 900001],
        final_seed_sha256=digest([3000000, 3000001]),
        final_path_count=16,
    )


def test_independent_black_scholes_reference_and_parity():
    c = Config(maturity=1, rate=0.05)
    price, delta = price_delta(c, 100, 1)
    assert float(price) == pytest.approx(10.450583572185565, abs=1e-12)
    assert float(delta) == pytest.approx(0.6368306511756191, abs=1e-12)
    p = Config(option="put", maturity=1, rate=0.05)
    put, put_delta = price_delta(p, 100, 1)
    assert float(put) == pytest.approx(5.573526022256971, abs=1e-12)
    assert float(put_delta) == pytest.approx(-0.3631693488243809, abs=1e-12)
    assert float(price - put) == pytest.approx(100 - 100 * math.exp(-0.05), abs=1e-12)
    for option, expected, deltas in [
        ("call", [0, 0, 10], [0, 0.5, 1]),
        ("put", [10, 0, 0], [-1, -0.5, 0]),
    ]:
        payoff, result = price_delta(Config(option=option), [90, 100, 110], 0)
        np.testing.assert_array_equal(payoff, expected)
        np.testing.assert_array_equal(result, deltas)


@pytest.mark.parametrize(
    "index,location",
    [(0, (0, 0)), (0, (3, 1)), (1, (2,)), (2, (1, 2)), (3, (0,)), (4, (1, 0)), (5, (0,))],
)
def test_adjoint_against_independent_finite_difference(index, location):
    c = Config(steps=5, hidden=4, cost_bps=30, borrowing_spread=0.04)
    sample = paths(c, 42, 8)
    w = initialize(c, 10)
    w[5][0] += 0.4  # Exercise negative funded cash, trading costs and prior-position recurrence.
    expected = rollout(c, sample, w, gradient=True)["gradients"][index][location]
    epsilon = 1e-6
    original = w[index][location]
    w[index][location] = original + epsilon
    plus = rollout(c, sample, w)["loss"]
    w[index][location] = original - epsilon
    minus = rollout(c, sample, w)["loss"]
    assert expected == pytest.approx((plus - minus) / (2 * epsilon), rel=1e-5, abs=1e-6)


@pytest.mark.parametrize("option", ["call", "put"])
def test_cash_funding_cost_and_settlement_reconstructed(option):
    c = Config(option=option, steps=8, hidden=4, cost_bps=23, borrowing_spread=0.07)
    sample = paths(c, 11, 8)
    result = rollout(c, sample, initialize(c, 3), trace=True)
    cash, previous, costs, funding = premium(c), 0.0, 0.0, 0.0
    for event in result["trace"]:
        position, spot = event["position"], event["spot"]
        delta = position - previous
        cost = abs(delta) * spot * 23 / 10000
        after = cash - delta * spot - cost
        rate = c.rate + (c.borrowing_spread if after < 0 else 0)
        next_cash = after * math.exp(rate * c.maturity / c.steps)
        assert event["trade"] == pytest.approx(delta)
        assert event["cost"] == pytest.approx(cost)
        assert event["cash_after"] == pytest.approx(next_cash, abs=1e-10)
        assert abs(position) <= c.max_position + 1e-12
        assert abs(position * spot) <= c.max_notional + 1e-10
        funding += next_cash - after
        costs += cost
        cash, previous = next_cash, position
    final = sample[0, -1]
    liquidation = abs(previous) * final * 23 / 10000
    wealth = cash + previous * final - liquidation
    payoff = max(final - c.strike, 0) if option == "call" else max(c.strike - final, 0)
    assert result["pnl"][0] == pytest.approx(wealth - payoff, abs=1e-10)
    assert result["costs"][0] == pytest.approx(costs + liquidation)
    assert result["funding"][0] == pytest.approx(funding)
    assert result["settlement"]["inventory_after"] == 0


def test_no_hedge_funding_closed_form_and_cost_zero():
    c = Config(steps=4, cost_bps=0, borrowing_spread=0, premium=7)
    sample = np.array([[100, 101, 102, 103, 104], [100, 99, 98, 97, 96]])
    result = rollout(c, sample, baseline="none")
    np.testing.assert_allclose(
        result["pnl"], [7 * math.exp(c.rate * c.maturity) - 4, 7 * math.exp(c.rate * c.maturity)]
    )
    assert result["costs"].sum() == result["turnover"].sum() == 0


def test_independent_projection_blocks_unsafe_policy_and_nonfinite(monkeypatch):
    c = Config(steps=4, max_notional=10)
    positions, _ = Risk.project(
        c, np.array([1000.0, -1000.0]), np.array([100.0, 200.0]), np.array([False, True])
    )
    np.testing.assert_allclose(positions, [0.1, 0])
    with pytest.raises(ValueError):
        Risk.project(c, np.array([float("nan")]), np.array([100.0]), np.array([False]))
    import platform_deep_hedging.network as module

    monkeypatch.setattr(
        module,
        "policy",
        lambda config, weights, spots, tau, previous: (np.full(len(spots), 10000.0), None),
    )
    result = rollout(c, paths(c, 1, 8), initialize(c, 2), trace=True)
    assert result["risk_violations"].sum() == 0 and result["risk_limited"].all()
    assert all(abs(e["position"] * e["spot"]) <= 10 + 1e-10 for e in result["trace"])


def test_loss_latch_and_future_path_causality():
    c = Config(steps=4, hidden=4, stop_loss=0.01)
    zero = [np.zeros_like(v) for v in initialize(c, 1)]
    sample = np.array([[100, 200, 100, 100, 100], [100, 200, 100, 100, 100]])
    result = rollout(c, sample, zero, trace=True)
    assert [e["risk_stopped"] for e in result["trace"]] == [False, True, True, True]
    c = Config(steps=4, hidden=4)
    a = np.array([[100, 101, 102, 103, 104], [100, 99, 98, 97, 96]])
    b = a.copy()
    b[:, 3:] *= 2
    w = initialize(c, 2)
    first, second = rollout(c, a, w, trace=True), rollout(c, b, w, trace=True)
    assert [x["position"] for x in first["trace"][:3]] == [
        x["position"] for x in second["trace"][:3]
    ]


def test_actual_training_validation_and_frozen_model(artifact):
    assert artifact["training_transitions"] == 30 * 32 * 8
    assert artifact["best_epoch"] > 0
    assert digest(artifact["weights"]) != artifact["initial_weights_sha256"]
    assert (
        min(x["validation_mse"] for x in artifact["history"])
        < artifact["history"][0]["validation_mse"]
    )
    before = copy.deepcopy(artifact)
    report = evaluate(artifact, [3000000, 3000001], count=16, trace=True)
    assert artifact == before and report["training_disabled"]
    assert len(report["reports"][0]["pnl_distributions"]["learned"]) == 16
    gate = assess(artifact, [3000000, 3000001], count=16)["quality_gate"]
    assert gate["approved"] == (gate["lower_bound"] >= 0)
    assert gate["live_routing_allowed"] is False and gate["independent_risk_passed"]
    assert train(Config(steps=4, hidden=4), epochs=2, batch_size=8) == train(
        Config(steps=4, hidden=4), epochs=2, batch_size=8
    )


def test_quality_rejection_is_explicit(artifact):
    model = copy.deepcopy(artifact)
    model["minimum_improvement_lower_bound"] = 1000000
    model["sha256"] = digest({k: v for k, v in model.items() if k != "sha256"})
    assert not assess(model, [3000000, 3000001], count=16)["quality_gate"]["approved"]
    with pytest.raises(ValueError, match="commitment"):
        assess(artifact, [4000000, 4000001])


def test_tail_average_fractional_mass_independent():
    assert expected_shortfall([1, 2, 3, 4, 5], 0.7) == pytest.approx((5 + 0.5 * 4) / 1.5)
    assert expected_shortfall([1, 2], 0.95) == 2
    for sample, level in [([], 0.95), ([1], 1), ([float("inf")], 0.95)]:
        with pytest.raises(ValueError):
            expected_shortfall(sample, level)


@pytest.mark.parametrize(
    "options",
    [
        {"option": "american"},
        {"spot": 0},
        {"strike": True},
        {"maturity": -1},
        {"rate": 1},
        {"volatility": 0},
        {"drift": 1},
        {"steps": True},
        {"hidden": 100},
        {"cost_bps": -1},
        {"borrowing_spread": 1},
        {"max_position": 0},
        {"max_notional": 0},
        {"stop_loss": -1},
        {"premium": -1},
    ],
)
def test_invalid_configuration(options):
    with pytest.raises(ValueError):
        Config(**options)


@pytest.mark.parametrize(
    "options",
    [
        {"epochs": 1},
        {"batch_size": 1},
        {"seed": -1},
        {"validation_seeds": [1000, 900001]},
        {"validation_seeds": [1001, 900001]},
        {"validation_seeds": [1, 1]},
        {"validation_seeds": [True, 2]},
        {"learning_rate": 0},
        {"final_seed_sha256": "bad"},
        {"epochs": 1000, "batch_size": 1024},
    ],
)
def test_invalid_training(options):
    with pytest.raises(ValueError):
        train(Config(), **options)


@pytest.mark.parametrize(
    "values", [[1000, 4000000], [1001, 4000000], [900000, 4000000], [1, 1], [True, 2], [1], "bad"]
)
def test_split_reuse_and_invalid_seeds(artifact, values):
    with pytest.raises(ValueError):
        evaluate(artifact, values)


def resign(value):
    value["sha256"] = digest({k: v for k, v in value.items() if k != "sha256"})
    return value


@pytest.mark.parametrize(
    "mutate",
    [
        lambda x: x.update(version=True),
        lambda x: x.update(algorithm="pickle"),
        lambda x: x.update(weights=[]),
        lambda x: x["weights"][0].pop(),
        lambda x: x["weights"][0][0].__setitem__(0, 1e20),
        lambda x: x["weights"][0][0].__setitem__(0, True),
        lambda x: x.update(training_parameters={}),
        lambda x: x["training_parameters"].update(checkpoint_every=1),
        lambda x: x.update(training_transitions=1),
        lambda x: x.update(training_seeds=[1]),
        lambda x: x.update(validation_seeds=[1001, 900001]),
        lambda x: x.update(initial_weights_sha256="bad"),
        lambda x: x.update(history=[]),
        lambda x: x["history"][0].update(training_mse=1),
        lambda x: x["history"][1].update(validation_mse=-1),
        lambda x: x.update(best_epoch=0),
        lambda x: x.update(final_seed_sha256="bad"),
    ],
)
def test_tampered_provenance_rejects_even_with_new_hash(artifact, mutate):
    value = copy.deepcopy(artifact)
    mutate(value)
    with pytest.raises((ValueError, KeyError)):
        load_artifact(resign(value))


def test_invalid_schema_and_digest(artifact):
    with pytest.raises(ValueError):
        load_artifact({})
    with pytest.raises(ValueError, match="integrity"):
        load_artifact({**artifact, "sha256": "wrong"})
    for value in [[], {"x": 1}]:
        with pytest.raises(ValueError):
            config_from(value)
    assert config_from(asdict(Config())) == Config()


def test_external_path_contract_and_stress(artifact):
    config, _ = load_artifact(artifact)
    dataset = {
        "source": {"id": "original", "kind": "synthetic", "rights": "MIT original fixture"},
        "partition": "test",
        "times": np.linspace(0, config.maturity, config.steps + 1).tolist(),
        "path_ids": ["one", "two"],
        "paths": paths(config, 5000000, 2).tolist(),
    }
    result = evaluate_paths(artifact, dataset, trace=True)
    assert result["dataset_sha256"] == digest(dataset) and result["training_disabled"]
    stress = evaluate(
        artifact,
        [5000000, 5000001],
        count=8,
        scenario={"volatility": 0.4, "drift": -0.2, "cost_bps": 20, "borrowing_spread": 0.05},
    )
    assert stress["scenario"]["drift"] == -0.2
    for field, value in [
        ("partition", "train"),
        ("times", [0]),
        ("path_ids", ["same", "same"]),
        ("source", {}),
        ("paths", [[True] * 9] * 2),
    ]:
        bad = {**dataset, field: value}
        with pytest.raises(ValueError):
            evaluate_paths(artifact, bad)
    for options in [{"trace": 1}, {"count": 1}, {"scenario": {"steps": 10}}]:
        with pytest.raises(ValueError):
            evaluate(artifact, [5000000, 5000001], **options)


def test_invalid_paths_valuation_and_weight_helpers():
    c = Config(steps=4)
    for value in [
        [[100] * 5],
        [[100] * 4] * 2,
        [[99] * 5] * 2,
        [[100, 0, 100, 100, 100]] * 2,
        [[100, float("nan"), 100, 100, 100]] * 2,
    ]:
        with pytest.raises(ValueError):
            check_paths(c, value)
    for spot, tau in [(-1, 1), (100, -1), (float("inf"), 1)]:
        with pytest.raises(ValueError):
            price_delta(c, spot, tau)
    with pytest.raises(ValueError):
        rollout(c, paths(c, 1, 2), gradient=True)
    with pytest.raises(ValueError):
        rollout(c, paths(c, 1, 2), baseline="unknown")
    with pytest.raises(ValueError):
        read_weights(c, [])
    assert len(weights_to_json(initialize(c, 1))) == 6
    assert (
        comparison(c, paths(c, 1, 2), initialize(c, 2))["policies"]["learned"]["risk_violations"]
        == 0
    )


def test_final_sample_count_is_frozen(artifact):
    with pytest.raises(ValueError, match="path count"):
        assess(artifact, [3000000, 3000001], count=8)


def test_committed_release_artifact_and_failed_gate_are_consistent():
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    model = json.loads((root / "docs/release-model.json").read_text())
    report = json.loads((root / "docs/release-evaluation.json").read_text())
    load_artifact(model)
    assert report["artifact_sha256"] == model["sha256"]
    assert report["normal"]["evaluation"]["artifact_sha256"] == model["sha256"]
    assert digest(report["normal"]["evaluation"]["evaluation_seeds"]) == model["final_seed_sha256"]
    assert report["normal"]["evaluation"]["paths_per_seed"] == model["final_path_count"]
    gate = report["normal"]["quality_gate"]
    assert not gate["approved"] and gate["lower_bound"] < gate["minimum_lower_bound"]
