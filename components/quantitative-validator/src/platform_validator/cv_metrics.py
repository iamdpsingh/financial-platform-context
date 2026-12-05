"""Purged & Embargoed CV, Combinatorial Purged CV (CPCV/PBO), and Deflated Sharpe Ratio (DSR)."""

import itertools
import math

import numpy as np
from scipy.stats import kurtosis, norm, skew


def purged_kfold_splits(
    n_samples: int,
    *,
    n_splits: int = 5,
    purge_gap: int = 2,
    embargo_count: int = 1,
) -> list[dict]:
    """Generate purged and embargoed K-fold index splits avoiding overlapping label leakage."""
    if n_samples < n_splits * 3 or n_splits < 2 or purge_gap < 0 or embargo_count < 0:
        raise ValueError("Invalid purged K-fold parameters")
    fold_sizes = np.full(n_splits, n_samples // n_splits, dtype=int)
    fold_sizes[: n_samples % n_splits] += 1
    splits = []
    start = 0
    for fold_idx, size in enumerate(fold_sizes):
        end = start + int(size)
        test_idx = list(range(start, end))
        purge_lo = max(0, start - purge_gap)
        embargo_hi = min(n_samples, end + purge_gap + embargo_count)
        train_idx = [i for i in range(n_samples) if i < purge_lo or i >= embargo_hi]
        splits.append({"fold": fold_idx, "train_indices": train_idx, "test_indices": test_idx})
        start = end
    return splits


def deflated_sharpe_ratio(
    returns: list[float],
    *,
    n_trials: int,
    periods_per_year: int = 252,
) -> dict:
    """Compute Bailey & Lopez de Prado (2014) Deflated Sharpe Ratio accounting for skew, kurtosis, and trials."""
    r = np.asarray(returns, dtype=float)
    if len(r) < 10 or n_trials < 1:
        raise ValueError("At least 10 returns and n_trials >= 1 required")
    std = float(np.std(r, ddof=1))
    if std <= 1e-12:
        raise ValueError("Non-zero return variance required for DSR")
    sr_obs = float(np.mean(r)) / std
    sr_ann = sr_obs * math.sqrt(periods_per_year)
    g3 = float(skew(r, bias=False))
    g4 = float(kurtosis(r, fisher=False, bias=False))

    # Expected maximum Sharpe ratio across N independent trials (Euler-Mascheroni approximation)
    euler = 0.5772156649
    if n_trials == 1:
        sr_bench = 0.0
    else:
        z1 = norm.ppf(1.0 - 1.0 / n_trials)
        z2 = norm.ppf(1.0 - 1.0 / (n_trials * math.e))
        sr_bench = ((1.0 - euler) * z1 + euler * z2) / math.sqrt(len(r) - 1)

    denom_inner = max(1e-12, 1.0 - g3 * sr_obs + ((g4 - 1.0) / 4.0) * (sr_obs**2))
    z_stat = (sr_obs - sr_bench) * math.sqrt(len(r) - 1) / math.sqrt(denom_inner)
    dsr = float(norm.cdf(z_stat))
    return {
        "observed_sr_per_period": sr_obs,
        "observed_sr_annualized": sr_ann,
        "benchmark_sr_per_period": float(sr_bench),
        "skewness": g3,
        "kurtosis": g4,
        "n_trials": n_trials,
        "dsr": dsr,
        "passed_95": bool(dsr >= 0.95),
    }


def combinatorial_purged_cv_pbo(
    strategy_returns: dict[str, list[float]],
    *,
    n_groups: int = 6,
    k_test: int = 2,
    purge_gap: int = 1,
) -> dict:
    """Compute Combinatorial Purged CV and Probability of Backtest Overfitting (PBO) across candidates."""
    names = sorted(strategy_returns)
    if len(names) < 2:
        raise ValueError("At least 2 candidate strategies required for PBO")
    mat = np.column_stack([np.asarray(strategy_returns[n], dtype=float) for n in names])
    t_len, n_strat = mat.shape
    if t_len < n_groups * 4 or not 1 <= k_test < n_groups:
        raise ValueError("Insufficient observations or invalid CPCV group parameters")

    groups = np.array_split(np.arange(t_len), n_groups)
    logits = []
    oos_best_sharpes = []
    for test_combo in itertools.combinations(range(n_groups), k_test):
        test_set = set(np.concatenate([groups[g] for g in test_combo]).tolist())
        # Purge boundary around each contiguous test group
        excluded = set(test_set)
        for g in test_combo:
            lo = max(0, int(groups[g][0]) - purge_gap)
            hi = min(t_len, int(groups[g][-1]) + purge_gap + 1)
            excluded.update(range(lo, hi))
        train_idx = [i for i in range(t_len) if i not in excluded]
        test_idx = sorted(test_set)
        if len(train_idx) < 5 or len(test_idx) < 5:
            continue

        is_mat = mat[train_idx]
        oos_mat = mat[test_idx]
        is_sr = np.mean(is_mat, axis=0) / np.maximum(np.std(is_mat, axis=0, ddof=1), 1e-12)
        oos_sr = np.mean(oos_mat, axis=0) / np.maximum(np.std(oos_mat, axis=0, ddof=1), 1e-12)
        best_idx = int(np.argmax(is_sr))
        # Relative OOS rank omega in (0, 1)
        rank = float(np.sum(oos_sr <= oos_sr[best_idx]))
        omega = min(max(rank / (n_strat + 1.0), 1e-6), 1.0 - 1e-6)
        logits.append(math.log(omega / (1.0 - omega)))
        oos_best_sharpes.append(float(oos_sr[best_idx]))

    if not logits:
        raise ValueError("No valid CPCV combinations formed")
    pbo = float(np.mean([1.0 if lg < 0.0 else 0.0 for lg in logits]))
    return {
        "n_combinations": len(logits),
        "pbo": pbo,
        "median_logit": float(np.median(logits)),
        "mean_selected_oos_sr": float(np.mean(oos_best_sharpes)),
        "overfit_warning": bool(pbo >= 0.5),
    }
