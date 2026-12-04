import copy
import math

import pytest

from platform_deep_hedging import Config, hedge, train
from platform_deep_hedging.cli import run
from platform_deep_hedging.inference import stamp
from platform_deep_hedging.market import digest, premium


@pytest.fixture(scope="module")
def model():
    return train(Config(steps=4, hidden=4), epochs=10, batch_size=16)


def observation():
    return {
        "spot": 100,
        "remaining_years": 0.25,
        "previous_position": 0,
        "cash": premium(Config()),
        "risk_stopped": False,
        "observed_at": "2026-01-01T00:00:00Z",
        "available_at": "2026-01-01T00:00:00.010Z",
        "decision_at": "2026-01-01T00:00:00.020Z",
    }


def test_one_observation_inference_is_frozen_bounded_and_settles(model):
    before = copy.deepcopy(model)
    obs = observation()
    result = run({"action": "hedge", "artifact": model, "observation": obs})
    assert result == hedge(model, obs) and model == before
    assert abs(result["target_position"]) <= 2 and abs(result["target_position"] * 100) <= 250
    assert result["trade_shares"] == result["target_position"]
    # Constant network parameters give an independent exact hedge-inference reference.
    fixture = copy.deepcopy(model)

    def zero(value):
        return [zero(v) for v in value] if isinstance(value, list) else 0.0

    fixture["weights"] = zero(fixture["weights"])
    fixture["weights"][5][0] = math.atanh(0.25)
    fixture["sha256"] = digest({k: v for k, v in fixture.items() if k != "sha256"})
    assert hedge(fixture, obs)["target_position"] == pytest.approx(0.5, abs=1e-14)

    assert not result["live_routing_allowed"] and result["route"] == "simulation"
    for change in [{"risk_stopped": True}, {"cash": -100000}]:
        stopped = hedge(model, {**obs, **change})
        assert stopped["risk_stopped"] and stopped["target_position"] == 0
    expiry = hedge(model, {**obs, "previous_position": 0.5, "remaining_years": 0})
    assert (
        expiry["settlement_due"]
        and expiry["target_position"] == 0
        and expiry["trade_shares"] == -0.5
    )
    with pytest.raises(ValueError):
        run({"action": "hedge", "extra": 1})


@pytest.mark.parametrize(
    "change",
    [
        {"available_at": "2026-01-01T00:01:00Z"},
        {"decision_at": "2026-01-01T00:00:06Z"},
        {"spot": 0},
        {"remaining_years": 1},
        {"cash": True},
        {"risk_stopped": 1},
        {"observed_at": "2026-01-01"},
    ],
)
def test_invalid_inference_observations(model, change):
    with pytest.raises(ValueError):
        hedge(model, {**observation(), **change})
    with pytest.raises(ValueError):
        hedge(model, {})
    for value in [None, "x" * 65]:
        with pytest.raises(ValueError):
            stamp(value)
