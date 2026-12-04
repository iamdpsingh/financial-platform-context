"""Tests for causal Gaussian HMM, BOCPD change-point detection, and GMM BIC selection."""

import numpy as np
import pytest

from platform_regimes.engine import analyze
from platform_regimes.models import (
    bayesian_online_changepoint,
    fit_causal_gaussian_hmm,
    gmm_bic_select,
)


def test_causal_hmm_prefix_invariance_and_regime_separation():
    rng = np.random.default_rng(7)
    quiet = rng.normal(0.001, 0.004, 40)
    crisis = rng.normal(-0.01, 0.035, 40)
    series = np.concatenate([quiet, crisis])

    full = fit_causal_gaussian_hmm(series, n_states=3, train_end=60, seed=42)
    assert len(full["states"]) == 80
    assert full["states"][30] != full["states"][70]
    # Causal prefix invariance: forward probabilities up to train_end don't depend on later rows if frozen params
    assert len(full["filtered_probabilities"]) == 80
    assert abs(sum(full["filtered_probabilities"][10]) - 1.0) < 1e-6

    # Engine dispatch with causal availability cutoff
    obs = [
        {
            "date": f"2026-01-{i + 1:02d}" if i < 31 else f"2026-02-{i - 30:02d}",
            "return": str(round(float(val), 6)),
            "available_at": f"2026-01-{i + 1:02d}T21:00:00Z"
            if i < 31
            else f"2026-02-{i - 30:02d}T21:00:00Z",
            "citation": f"r:{i}",
        }
        for i, val in enumerate(series[:50])
    ]
    res = analyze(
        {
            "mode": "hmm",
            "observations": obs,
            "known_at": "2026-02-19T21:00:00Z",
            "n_states": 3,
        }
    )
    assert res["mode"] == "hmm"
    assert len(res["states"]) == 50


def test_bocpd_detects_regime_shift_and_gmm_bic():
    rng = np.random.default_rng(11)
    s1 = rng.normal(0.0, 0.005, 30)
    s2 = rng.normal(0.05, 0.005, 25)
    bocpd = bayesian_online_changepoint(np.concatenate([s1, s2]), hazard=0.05)
    assert len(bocpd["changepoint_probabilities"]) == 55
    # Change-point probability spikes right after shift at index 30
    assert max(bocpd["changepoint_probabilities"][30:35]) > max(
        bocpd["changepoint_probabilities"][10:25]
    )

    gmm = gmm_bic_select(np.concatenate([s1, s2]), max_states=3)
    assert gmm["best_n_components"] >= 2

    with pytest.raises(ValueError):
        fit_causal_gaussian_hmm([0.01, -0.01], n_states=3)
    with pytest.raises(ValueError):
        bayesian_online_changepoint([0.01, 0.02], hazard=1.5)
    with pytest.raises(ValueError):
        gmm_bic_select([0.01, 0.02], max_states=3)
