"""Tests for PyTorch Heston stochastic-volatility and CVaR/entropic deep hedging."""

import pytest

from platform_deep_hedging.cli import run
from platform_deep_hedging.market import Config
from platform_deep_hedging.torch_hedge import heston_paths, train_torch_deep_hedger


def test_torch_heston_cvar_and_entropic_hedging():
    cfg = Config(steps=12, hidden=8)
    spots = heston_paths(cfg, seed=77, count=32)
    assert spots.shape == (32, 13)
    assert (spots > 0).all()

    cvar_res = train_torch_deep_hedger(
        cfg,
        dynamics="heston",
        objective="cvar",
        epochs=15,
        train_count=64,
        eval_count=64,
        seed=100,
    )
    assert cvar_res["framework"] == "pytorch"
    assert cvar_res["final_loss"] <= cvar_res["initial_loss"] + 1e-3
    assert (
        cvar_res["evaluation"]["neural"]["cvar_loss"] <= cvar_res["evaluation"]["none"]["cvar_loss"]
    )

    ent_res = run(
        {
            "action": "torch_hedge",
            "config": {"steps": 10, "option": "put"},
            "dynamics": "gbm",
            "objective": "entropic",
            "epochs": 8,
            "train_count": 32,
            "eval_count": 32,
        }
    )
    assert ent_res["objective"] == "entropic"
    assert "delta" in ent_res["evaluation"]


def test_torch_hedging_validation():
    cfg = Config(steps=10)
    with pytest.raises(ValueError):
        heston_paths(cfg, seed=1, count=10, rho=1.5)
    with pytest.raises(ValueError):
        train_torch_deep_hedger(cfg, dynamics="unknown")
    with pytest.raises(ValueError):
        train_torch_deep_hedger(
            cfg, dynamics="gbm", objective="unknown", epochs=2, train_count=16, eval_count=16
        )
