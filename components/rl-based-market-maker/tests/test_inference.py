import copy

import pytest

from platform_market_maker import quote
from platform_market_maker.cli import run
from platform_market_maker.engine import Config, digest, train


@pytest.fixture(scope="module")
def model():
    return train(Config(horizon=5), episodes=4)


def observation():
    return {
        "bid": 999,
        "ask": 1001,
        "previous_mid": 1000,
        "inventory": 0,
        "cash_ticks": 100000,
        "step": 0,
        "risk_stopped": False,
        "observed_at": "2026-01-01T00:00:00Z",
        "available_at": "2026-01-01T00:00:00.010Z",
        "decision_at": "2026-01-01T00:00:00.020Z",
    }


def test_causal_bounded_quote_and_cli(model):
    before = copy.deepcopy(model)
    obs = observation()
    result = run({"action": "quote", "artifact": model, "observation": obs})
    assert result == quote(model, obs) and model == before
    assert result["live_routing_allowed"] is False
    # Constant test Q table gives an independent exact two-sided quoting reference.
    fixture = copy.deepcopy(model)
    fixture["q"] = [[1.0] + [0.0] * 6 for _ in fixture["q"]]
    fixture["sha256"] = digest({k: v for k, v in fixture.items() if k != "sha256"})
    expected = quote(fixture, obs)["quotes"]
    assert expected == [
        {"side": "buy", "price_ticks": 999, "quantity": 1, "route": "simulation"},
        {"side": "sell", "price_ticks": 1001, "quantity": 1, "route": "simulation"},
    ]
    limited = quote(fixture, {**obs, "inventory": 4})
    assert [q["side"] for q in limited["quotes"]] == ["sell"]

    for order in result["quotes"]:
        assert order["quantity"] == 1 and order["route"] == "simulation"
        assert order["price_ticks"] < 1001 if order["side"] == "buy" else order["price_ticks"] > 999
    for changed in [{"risk_stopped": True}, {"cash_ticks": 0}]:
        stopped = quote(model, {**obs, **changed})
        assert stopped["risk_stopped"] and not stopped["quotes"]
    with pytest.raises(ValueError):
        run({"action": "quote", "extra": 1})


@pytest.mark.parametrize(
    "change",
    [
        {"available_at": "2026-01-01T00:01:00Z"},
        {"decision_at": "2026-01-01T00:00:06Z"},
        {"bid": 1001},
        {"inventory": 100},
        {"cash_ticks": True},
        {"risk_stopped": 1},
        {"step": 5},
    ],
)
def test_inference_rejects_invalid_or_unavailable_observations(model, change):
    with pytest.raises(ValueError):
        quote(model, {**observation(), **change})
    with pytest.raises(ValueError):
        quote(model, {})
