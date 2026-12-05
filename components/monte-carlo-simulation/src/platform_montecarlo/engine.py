"""Seeded bounded Gaussian portfolio return scenarios with explicit supplied covariance."""

import math
import random
import statistics

from .common import integer, num, obj, precision, rows
from .copula import jump_diffusion_simulation, student_t_copula_simulation


def cholesky(matrix):
    n = len(matrix)
    result = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            residual = matrix[i][j] - sum(result[i][k] * result[j][k] for k in range(j))
            if i == j:
                if residual < -1e-12:
                    raise ValueError("Covariance must be positive semidefinite")
                result[i][j] = math.sqrt(max(0, residual))
            elif result[j][j] > 1e-15:
                result[i][j] = residual / result[j][j]
            elif abs(residual) > 1e-12:
                raise ValueError("Inconsistent degenerate covariance")
    return result


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("mode") in {"t_copula", "jump_diffusion"}:
        if request["mode"] == "t_copula":
            return student_t_copula_simulation(
                seed=int(request["seed"]),
                paths=int(request["paths"]),
                means=request["means"],
                stds=request["stds"],
                correlation=request["correlation"],
                weights=request["weights"],
                nav=float(request["nav"]),
                df=float(request.get("df", 5.0)),
                confidence=float(request.get("confidence", 0.99)),
            )
        return jump_diffusion_simulation(
            seed=int(request["seed"]),
            paths=int(request["paths"]),
            spot=float(request["spot"]),
            maturity=float(request["maturity"]),
            rate=float(request["rate"]),
            volatility=float(request["volatility"]),
            jump_intensity=float(request["jump_intensity"]),
            jump_mean=float(request["jump_mean"]),
            jump_std=float(request["jump_std"]),
            steps=int(request.get("steps", 20)),
        )

    obj(request, ["seed", "paths", "mean_returns", "covariance", "weights", "nav"])
    seed = integer(request["seed"], 0, 2**63 - 1)
    paths = integer(request["paths"], 2, 100000)
    means = [float(num(v)) for v in rows(request["mean_returns"], maximum=20)]
    weights = [float(num(v)) for v in rows(request["weights"], maximum=20)]
    n = len(means)
    cov = request["covariance"]
    nav = float(num(request["nav"], minimum=0))
    if nav <= 0 or len(weights) != n or len(rows(cov, maximum=20)) != n:
        raise ValueError("Matching asset dimensions and positive NAV required")
    matrix = []
    for row in cov:
        if len(rows(row, maximum=20)) != n:
            raise ValueError("Square covariance required")
        matrix.append([float(num(v)) for v in row])
    if any(abs(matrix[i][j] - matrix[j][i]) > 1e-12 for i in range(n) for j in range(n)):
        raise ValueError("Symmetric covariance required")
    factor = cholesky(matrix)
    rng = random.Random(seed)  # noqa: S311 — seeded research simulation, not cryptography
    values = []
    for _ in range(paths):
        z = [rng.gauss(0, 1) for _ in range(n)]
        asset = [means[i] + math.fsum(factor[i][k] * z[k] for k in range(i + 1)) for i in range(n)]
        values.append(math.fsum(w * r for w, r in zip(weights, asset, strict=True)) * nav)
    ordered = sorted(values)
    sample_mean = statistics.mean(values)
    sd = statistics.stdev(values)
    se = sd / math.sqrt(paths)
    analytic_mean = nav * math.fsum(w * m for w, m in zip(weights, means, strict=True))
    variance = (
        nav
        * nav
        * math.fsum(weights[i] * matrix[i][j] * weights[j] for i in range(n) for j in range(n))
    )
    return {
        "seed": seed,
        "paths": paths,
        "mean_pnl": sample_mean,
        "standard_deviation": sd,
        "standard_error_mean": se,
        "normal_95_mean_interval": [sample_mean - 1.96 * se, sample_mean + 1.96 * se],
        "analytic_mean_pnl": analytic_mean,
        "analytic_standard_deviation": math.sqrt(max(0, variance)),
        "pnl_quantiles": {
            "p01": ordered[max(0, math.ceil(0.01 * paths) - 1)],
            "p50": ordered[math.ceil(0.5 * paths) - 1],
            "p99": ordered[math.ceil(0.99 * paths) - 1],
        },
        "first_pnl_samples": values[:10],
        "assumptions": "single-horizon arithmetic Gaussian returns, Python Random/gauss pinned runtime; unbounded tails and supplied covariance, no empirical market calibration",
    }
