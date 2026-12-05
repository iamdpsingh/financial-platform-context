"""Tests for Student-t copula Monte Carlo and Merton jump-diffusion simulation."""

import pytest

from platform_montecarlo.engine import analyze


def test_t_copula_and_jump_diffusion():
    cop = analyze(
        {
            "mode": "t_copula",
            "seed": 42,
            "paths": 2000,
            "means": [0.001, 0.001],
            "stds": [0.02, 0.03],
            "correlation": [[1.0, 0.6], [0.6, 1.0]],
            "weights": [0.5, 0.5],
            "nav": 100_000.0,
            "df": 4.0,
            "confidence": 0.99,
        }
    )
    assert cop["expected_shortfall"] >= cop["var"] > 0
    assert 0.1 < cop["tail_dependence"]["0-1"] < 0.8

    jd = analyze(
        {
            "mode": "jump_diffusion",
            "seed": 7,
            "paths": 1000,
            "spot": 100.0,
            "maturity": 0.25,
            "rate": 0.02,
            "volatility": 0.2,
            "jump_intensity": 2.0,
            "jump_mean": -0.05,
            "jump_std": 0.08,
            "steps": 15,
        }
    )
    assert jd["es_99_loss"] >= jd["var_99_loss"] > 0


def test_copula_validation():
    with pytest.raises(ValueError):
        analyze(
            {
                "mode": "t_copula",
                "seed": 1,
                "paths": 100,
                "means": [0.0],
                "stds": [0.01],
                "correlation": [[1.0]],
                "weights": [1.0],
                "nav": 100.0,
                "df": 1.5,
            }
        )
    with pytest.raises(ValueError):
        analyze(
            {
                "mode": "jump_diffusion",
                "seed": 1,
                "paths": 100,
                "spot": -10.0,
                "maturity": 0.5,
                "rate": 0.02,
                "volatility": 0.2,
                "jump_intensity": 1.0,
                "jump_mean": 0.0,
                "jump_std": 0.1,
            }
        )
