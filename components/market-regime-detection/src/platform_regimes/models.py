"""Causal Gaussian HMM filtering, Bayesian Online Change-Point Detection (BOCPD), and GMM clustering."""

import math

import numpy as np
from scipy.special import gammaln, logsumexp
from sklearn.mixture import GaussianMixture


def _log_gaussian_pdf(x: np.ndarray, mean: np.ndarray, var: np.ndarray) -> np.ndarray:
    var = np.maximum(var, 1e-10)
    return -0.5 * np.sum(np.log(2.0 * np.pi * var) + ((x - mean) ** 2) / var, axis=-1)


def fit_causal_gaussian_hmm(
    observations: np.ndarray,
    *,
    n_states: int = 3,
    n_iter: int = 40,
    seed: int = 42,
    train_end: int | None = None,
) -> dict:
    """Fit Gaussian HMM on prefix [0:train_end] and run strictly causal forward filtering across all t."""
    x = np.asarray(observations, dtype=float)
    if x.ndim == 1:
        x = np.column_stack([x, np.abs(x)])
    t_len, d = x.shape
    if t_len < max(12, n_states * 4):
        raise ValueError("Insufficient observations for HMM regime fitting")
    split = train_end if train_end is not None else t_len
    if not n_states * 3 <= split <= t_len:
        raise ValueError("Invalid HMM train_end boundary")

    x_train = x[:split]
    rng = np.random.default_rng(seed)
    gmm = GaussianMixture(
        n_components=n_states, covariance_type="diag", random_state=seed, n_init=3
    )
    gmm.fit(x_train)
    means = gmm.means_.copy()
    vars_ = np.maximum(gmm.covariances_.copy(), 1e-6)
    pi = np.full(n_states, 1.0 / n_states)
    trans = (
        np.full((n_states, n_states), 0.1 / max(1, n_states - 1))
        if n_states > 1
        else np.ones((1, 1))
    )
    if n_states > 1:
        np.fill_diagonal(trans, 0.9)
    trans = trans / trans.sum(axis=1, keepdims=True)

    # Baum-Welch EM strictly on x_train (no future leakage)
    for _ in range(n_iter):
        log_b = np.stack(
            [_log_gaussian_pdf(x_train, means[k], vars_[k]) for k in range(n_states)], axis=1
        )
        log_alpha = np.zeros((split, n_states))
        log_alpha[0] = np.log(np.maximum(pi, 1e-12)) + log_b[0]
        log_trans = np.log(np.maximum(trans, 1e-12))
        for t in range(1, split):
            log_alpha[t] = logsumexp(log_alpha[t - 1][:, None] + log_trans, axis=0) + log_b[t]

        log_beta = np.zeros((split, n_states))
        for t in range(split - 2, -1, -1):
            log_beta[t] = logsumexp(
                log_trans + log_b[t + 1][None, :] + log_beta[t + 1][None, :], axis=1
            )

        log_gamma = log_alpha + log_beta
        log_gamma -= logsumexp(log_gamma, axis=1, keepdims=True)
        gamma = np.exp(log_gamma)

        xi_sum = np.zeros((n_states, n_states))
        for t in range(split - 1):
            log_xi = (
                log_alpha[t][:, None] + log_trans + log_b[t + 1][None, :] + log_beta[t + 1][None, :]
            )
            log_xi -= logsumexp(log_xi)
            xi_sum += np.exp(log_xi)

        pi = np.maximum(gamma[0], 1e-6)
        pi /= pi.sum()
        row_sums = np.maximum(xi_sum.sum(axis=1, keepdims=True), 1e-8)
        trans = np.maximum(xi_sum / row_sums, 1e-6)
        trans /= trans.sum(axis=1, keepdims=True)
        denom = np.maximum(gamma.sum(axis=0), 1e-8)
        for k in range(n_states):
            means[k] = (gamma[:, k : k + 1] * x_train).sum(axis=0) / denom[k]
            diff = x_train - means[k]
            vars_[k] = np.maximum((gamma[:, k : k + 1] * (diff**2)).sum(axis=0) / denom[k], 1e-5)
        # Deterministic tiny tie-break perturbation avoided; keep pure EM
        _ = rng

    # Order states by volatility proxy (std of first feature) ascending
    order = np.argsort(vars_[:, 0])
    means = means[order]
    vars_ = vars_[order]
    pi = pi[order]
    trans = trans[np.ix_(order, order)]

    # Strictly causal forward filtering across 0..t_len-1
    log_b_all = np.stack(
        [_log_gaussian_pdf(x, means[k], vars_[k]) for k in range(n_states)], axis=1
    )
    log_trans = np.log(np.maximum(trans, 1e-12))
    filtered_probs = np.zeros((t_len, n_states))
    log_f = np.log(np.maximum(pi, 1e-12)) + log_b_all[0]
    log_norm = logsumexp(log_f)
    filtered_probs[0] = np.exp(log_f - log_norm)
    total_ll = float(log_norm)
    for t in range(1, t_len):
        log_pred = logsumexp((log_f - log_norm)[:, None] + log_trans, axis=0)
        log_f = log_pred + log_b_all[t]
        log_norm = logsumexp(log_f)
        filtered_probs[t] = np.exp(log_f - log_norm)
        total_ll += float(log_norm)

    labels = (
        ["low_vol", "moderate", "high_vol"]
        if n_states == 3
        else [f"state_{i}" for i in range(n_states)]
    )
    states = [labels[int(np.argmax(p))] for p in filtered_probs]
    return {
        "n_states": n_states,
        "train_end": split,
        "log_likelihood": total_ll,
        "transition_matrix": trans.tolist(),
        "state_means": means.tolist(),
        "state_stds": np.sqrt(vars_).tolist(),
        "state_labels": labels,
        "filtered_probabilities": filtered_probs.tolist(),
        "states": states,
    }


def bayesian_online_changepoint(
    series: np.ndarray,
    *,
    hazard: float = 0.02,
    mu0: float = 0.0,
    kappa0: float = 1.0,
    alpha0: float = 2.0,
    beta0: float = 0.0004,
    max_run_length: int = 250,
) -> dict:
    """Adams & MacKay (2007) exact causal Bayesian Online Change-Point Detection with NIG prior."""
    x = np.asarray(series, dtype=float)
    if x.ndim != 1 or len(x) < 3:
        raise ValueError("1D series of length >= 3 required for BOCPD")
    if not 0.0 < hazard < 1.0:
        raise ValueError("Hazard rate must be in (0, 1)")

    mu = np.array([mu0], dtype=float)
    kappa = np.array([kappa0], dtype=float)
    alpha = np.array([alpha0], dtype=float)
    beta = np.array([beta0], dtype=float)
    run_probs = np.array([1.0], dtype=float)

    cp_probs = []
    map_run_lengths = []
    for val in x:
        # Student-t predictive density for each existing run length
        df = 2.0 * alpha
        scale_sq = beta * (kappa + 1.0) / (alpha * kappa)
        z = (val - mu) ** 2 / (df * scale_sq)
        log_pred = (
            gammaln((df + 1.0) / 2.0)
            - gammaln(df / 2.0)
            - 0.5 * np.log(df * math.pi * scale_sq)
            - ((df + 1.0) / 2.0) * np.log1p(z)
        )
        pred = np.exp(log_pred)

        growth = run_probs * pred * (1.0 - hazard)
        changepoint = float(np.sum(run_probs * pred * hazard))
        new_run = np.concatenate([[changepoint], growth])[: max_run_length + 1]
        total = float(np.sum(new_run))
        new_run = new_run / total if total > 0 else np.eye(1, len(new_run))[0]

        cp_probs.append(float(new_run[0]))
        map_run_lengths.append(int(np.argmax(new_run)))
        run_probs = new_run

        # Conjugate NIG posterior update
        mu_next = (kappa * mu + val) / (kappa + 1.0)
        kappa_next = kappa + 1.0
        alpha_next = alpha + 0.5
        beta_next = beta + 0.5 * kappa * ((val - mu) ** 2) / (kappa + 1.0)

        mu = np.concatenate([[mu0], mu_next])[: max_run_length + 1]
        kappa = np.concatenate([[kappa0], kappa_next])[: max_run_length + 1]
        alpha = np.concatenate([[alpha0], alpha_next])[: max_run_length + 1]
        beta = np.concatenate([[beta0], beta_next])[: max_run_length + 1]

    return {
        "hazard": hazard,
        "changepoint_probabilities": cp_probs,
        "map_run_lengths": map_run_lengths,
    }


def gmm_bic_select(observations: np.ndarray, *, max_states: int = 4, seed: int = 42) -> dict:
    """Fit GaussianMixture models for k=1..max_states and select lowest BIC."""
    x = np.asarray(observations, dtype=float)
    if x.ndim == 1:
        x = x[:, None]
    if len(x) < max_states * 3:
        raise ValueError("Insufficient observations for GMM selection")
    results = []
    best = None
    for k in range(1, max_states + 1):
        gm = GaussianMixture(n_components=k, covariance_type="full", random_state=seed, n_init=3)
        gm.fit(x)
        bic = float(gm.bic(x))
        aic = float(gm.aic(x))
        entry = {"n_components": k, "bic": bic, "aic": aic, "labels": gm.predict(x).tolist()}
        results.append(entry)
        if best is None or bic < best["bic"]:
            best = entry
    return {
        "best_n_components": best["n_components"],
        "best_bic": best["bic"],
        "candidates": results,
    }
