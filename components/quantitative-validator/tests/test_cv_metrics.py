"""Tests for Purged K-Fold, Combinatorial Purged CV (PBO), and Deflated Sharpe Ratio (DSR)."""

import numpy as np
import pytest

from platform_validator.engine import analyze


def test_purged_kfold_dsr_and_cpcv_pbo():
    splits_res = analyze(
        {
            "action": "purged-kfold",
            "n_samples": 50,
            "n_splits": 5,
            "purge_gap": 2,
            "embargo_count": 1,
        }
    )
    splits = splits_res["splits"]
    assert len(splits) == 5
    for sp in splits:
        tr = set(sp["train_indices"])
        te = set(sp["test_indices"])
        assert tr.isdisjoint(te)
        # Verify purge gap and embargo buffer around test fold
        lo, hi = min(te), max(te)
        for idx in range(max(0, lo - 2), min(50, hi + 4)):
            assert idx not in tr

    rng = np.random.default_rng(42)
    strong = rng.normal(0.003, 0.01, 120).tolist()
    dsr_strong = analyze({"action": "deflated-sharpe", "returns": strong, "n_trials": 5})
    assert dsr_strong["dsr"] > 0.8

    # Multiple-testing noise across many trials -> high PBO
    pure_noise = {f"s{i}": rng.normal(0.0, 0.01, 120).tolist() for i in range(6)}
    pbo_noise = analyze(
        {
            "action": "cpcv-pbo",
            "strategy_returns": pure_noise,
            "n_groups": 6,
            "k_test": 2,
            "purge_gap": 1,
        }
    )
    assert pbo_noise["n_combinations"] == 15
    assert 0.0 <= pbo_noise["pbo"] <= 1.0


def test_cv_metrics_validation():
    with pytest.raises(ValueError):
        analyze({"action": "purged-kfold", "n_samples": 5, "n_splits": 5})
    with pytest.raises(ValueError):
        analyze({"action": "deflated-sharpe", "returns": [0.0] * 12, "n_trials": 2})
    with pytest.raises(ValueError):
        analyze({"action": "cpcv-pbo", "strategy_returns": {"only_one": [0.01] * 30}})
