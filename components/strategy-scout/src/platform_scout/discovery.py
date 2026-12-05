"""Evolutionary symbolic alpha factor discovery and Bayesian Gaussian-Process search."""

import numpy as np
from scipy.stats import norm, spearmanr
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern


def _eval_expr(node: tuple, cols: dict[str, np.ndarray]) -> np.ndarray:
    op = node[0]
    if op == "col":
        return cols[node[1]]
    if op == "neg":
        return -_eval_expr(node[1], cols)
    if op == "tanh":
        return np.tanh(_eval_expr(node[1], cols))
    if op == "abs":
        return np.abs(_eval_expr(node[1], cols))
    if op == "zscore":
        a = _eval_expr(node[1], cols)
        s = float(np.std(a))
        return (a - float(np.mean(a))) / s if s > 1e-12 else np.zeros_like(a)
    a = _eval_expr(node[1], cols)
    b = _eval_expr(node[2], cols)
    if op == "add":
        return a + b
    if op == "sub":
        return a - b
    if op == "mul":
        return a * b
    if op == "div":
        return a / np.where(np.abs(b) > 1e-6, b, 1.0)
    raise ValueError(f"Unknown symbolic op {op}")


def _format_expr(node: tuple) -> str:
    op = node[0]
    if op == "col":
        return node[1]
    if op in {"neg", "tanh", "abs", "zscore"}:
        return f"{op}({_format_expr(node[1])})"
    return f"{op}({_format_expr(node[1])}, {_format_expr(node[2])})"


def _random_tree(rng: np.random.Generator, names: list[str], depth: int = 2) -> tuple:
    if depth <= 0 or rng.random() < 0.35:
        return ("col", str(rng.choice(names)))
    if rng.random() < 0.4:
        op = str(rng.choice(["neg", "tanh", "abs", "zscore"]))
        return (op, _random_tree(rng, names, depth - 1))
    op = str(rng.choice(["add", "sub", "mul", "div"]))
    return (op, _random_tree(rng, names, depth - 1), _random_tree(rng, names, depth - 1))


def _mutate(rng: np.random.Generator, node: tuple, names: list[str], depth: int = 2) -> tuple:
    if rng.random() < 0.35:
        return _random_tree(rng, names, depth)
    if node[0] == "col":
        return ("col", str(rng.choice(names)))
    if len(node) == 2:
        return (node[0], _mutate(rng, node[1], names, max(0, depth - 1)))
    if rng.random() < 0.5:
        return (node[0], _mutate(rng, node[1], names, max(0, depth - 1)), node[2])
    return (node[0], node[1], _mutate(rng, node[2], names, max(0, depth - 1)))


def discover_symbolic_alphas(
    features: dict[str, list[float]],
    forward_returns: list[float],
    *,
    population_size: int = 16,
    generations: int = 4,
    seed: int = 42,
) -> dict:
    """Evolve symbolic alpha trees and rank by out-of-sample Information Coefficient."""
    names = sorted(features)
    if len(names) < 2:
        raise ValueError("At least 2 feature columns required")
    cols = {n: np.asarray(features[n], dtype=float) for n in names}
    y = np.asarray(forward_returns, dtype=float)
    n = len(y)
    if n < 20 or any(len(c) != n for c in cols.values()):
        raise ValueError("Aligned feature/return series of length >= 20 required")
    split = int(0.65 * n)
    cols_tr = {k: v[:split] for k, v in cols.items()}
    cols_va = {k: v[split:] for k, v in cols.items()}
    y_tr, y_va = y[:split], y[split:]

    rng = np.random.default_rng(seed)
    pop = [_random_tree(rng, names, depth=2) for _ in range(population_size)]

    def score_tree(tree: tuple, c_map: dict[str, np.ndarray], target: np.ndarray) -> float:
        vals = _eval_expr(tree, c_map)
        if not np.all(np.isfinite(vals)) or np.std(vals) < 1e-12:
            return -1.0
        ic = float(spearmanr(vals, target).statistic)
        return 0.0 if np.isnan(ic) else abs(ic)

    for _ in range(generations):
        scored = sorted([(score_tree(t, cols_tr, y_tr), t) for t in pop], key=lambda x: -x[0])
        elites = [t for _, t in scored[: max(4, population_size // 3)]]
        next_pop = list(elites)
        while len(next_pop) < population_size:
            parent = elites[int(rng.integers(0, len(elites)))]
            next_pop.append(_mutate(rng, parent, names, depth=2))
        pop = next_pop

    seen = set()
    ranked = []
    for tree in pop:
        expr = _format_expr(tree)
        if expr in seen:
            continue
        seen.add(expr)
        tr_ic = score_tree(tree, cols_tr, y_tr)
        va_ic = score_tree(tree, cols_va, y_va)
        ranked.append({"expression": expr, "train_abs_ic": tr_ic, "validation_abs_ic": va_ic})
    ranked.sort(key=lambda x: (-x["validation_abs_ic"], -x["train_abs_ic"], x["expression"]))
    return {"mode": "symbolic_discovery", "split": split, "candidates": ranked[:8]}


def bayesian_gp_search(
    observations: list[dict],
    bounds: dict[str, list[float]],
    *,
    n_candidates: int = 3,
    seed: int = 42,
) -> dict:
    """Use Gaussian Process surrogate + Expected Improvement to propose next hyperparameter points."""
    names = sorted(bounds)
    if len(observations) < 3 or not names:
        raise ValueError("At least 3 evaluated points and nonempty bounds required")
    x_obs = np.array(
        [[float(obs["params"][k]) for k in names] for obs in observations], dtype=float
    )
    y_obs = np.array([float(obs["score"]) for obs in observations], dtype=float)

    gp = GaussianProcessRegressor(kernel=Matern(nu=2.5), normalize_y=True, random_state=seed)
    gp.fit(x_obs, y_obs)

    rng = np.random.default_rng(seed)
    lo = np.array([float(bounds[k][0]) for k in names])
    hi = np.array([float(bounds[k][1]) for k in names])
    pool = rng.uniform(lo, hi, size=(300, len(names)))
    mu, sigma = gp.predict(pool, return_std=True)
    best_y = float(np.max(y_obs))
    sigma = np.maximum(sigma, 1e-9)
    z = (mu - best_y) / sigma
    ei = (mu - best_y) * norm.cdf(z) + sigma * norm.pdf(z)
    top_idx = np.argsort(ei)[::-1][:n_candidates]

    proposals = [
        {
            "params": {name: float(pool[idx, j]) for j, name in enumerate(names)},
            "predicted_mean": float(mu[idx]),
            "predicted_std": float(sigma[idx]),
            "expected_improvement": float(ei[idx]),
        }
        for idx in top_idx
    ]
    return {"mode": "bayesian_search", "best_observed": best_y, "proposals": proposals}
