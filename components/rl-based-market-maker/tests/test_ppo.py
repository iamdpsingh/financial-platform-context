"""Tests for PyTorch Actor-Critic PPO market-making policy."""

import pytest

from platform_market_maker.cli import run
from platform_market_maker.engine import Config
from platform_market_maker.ppo import train_ppo_market_maker


def test_ppo_market_maker_training_and_evaluation():
    cfg = Config(horizon=25, inventory_limit=3)
    res = train_ppo_market_maker(
        cfg,
        epochs=4,
        episodes_per_epoch=4,
        seed=42,
        eval_seeds=[5001, 5002, 5003, 5004],
    )
    assert res["algorithm"] == "pytorch_ppo"
    assert len(res["history"]) == 4
    assert res["evaluation"]["seed_count"] == 4
    assert 0.0 <= res["evaluation"]["ppo_stopped_fraction"] <= 1.0
    assert len(res["weights"]["policy_weight"]) == 7

    cli_out = run(
        {
            "action": "ppo_train",
            "config": {"horizon": 20, "inventory_limit": 2},
            "epochs": 2,
            "episodes_per_epoch": 3,
            "eval_seeds": [6001, 6002],
        }
    )
    assert cli_out["algorithm"] == "pytorch_ppo"

    with pytest.raises(ValueError):
        train_ppo_market_maker(cfg, epochs=0)
