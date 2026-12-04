"""Export an actually fitted tiny synthetic regression; not a financial predictor."""

import argparse
from pathlib import Path
from statistics import linear_regression

from platform_models.common import canonical, sha


def train(version="v1", slope=2):
    x = [-2, -1, 0, 1, 2]
    y = [slope * value + 1 for value in x]
    fitted = linear_regression(x, y)
    return {
        "name": "signal",
        "version": version,
        "task": "linear_regression",
        "features": [{"name": "x", "minimum": -10.0, "maximum": 10.0}],
        "weights": [float(fitted.slope)],
        "bias": float(fitted.intercept),
        "training_source": "synthetic-exact-linear-demo",
        "training_digest": sha({"x": x, "y": y}),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    p.add_argument("--version", default="v1")
    p.add_argument("--slope", type=int, default=2)
    a = p.parse_args()
    Path(a.output).write_text(canonical(train(a.version, a.slope)) + "\n")


if __name__ == "__main__":
    main()
