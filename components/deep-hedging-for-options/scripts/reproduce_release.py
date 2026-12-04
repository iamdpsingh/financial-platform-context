"""Train/select only on declared data; assess a frozen model on committed final seeds."""

import argparse
import json
import platform
from pathlib import Path

from platform_deep_hedging.cli import run
from platform_deep_hedging.engine import assess, evaluate

parser = argparse.ArgumentParser()
parser.add_argument("--phase", choices=["train", "assess"], required=True)
args = parser.parse_args()
if args.phase == "train":
    artifact = run(json.loads(Path("examples/request.json").read_text()))
    Path("docs/release-model.json").write_text(json.dumps(artifact, indent=2) + "\n")
    print("Frozen model", artifact["sha256"], "checkpoint", artifact["best_epoch"])
else:
    artifact = json.loads(Path("docs/release-model.json").read_text())
    final = json.loads(Path("examples/final-seeds.json").read_text())
    report = {
        "python": platform.python_version(),
        "artifact_sha256": artifact["sha256"],
        "normal": assess(artifact, final),
        "stresses": [],
    }
    for i, scenario in enumerate(
        [
            {"volatility": 0.4, "drift": -0.2},
            {"volatility": 0.1, "drift": 0.2},
            {"cost_bps": 50, "borrowing_spread": 0.05},
        ]
    ):
        report["stresses"].append(
            evaluate(artifact, list(range(5000000 + 100 * i, 5000004 + 100 * i)), scenario=scenario)
        )
    Path("docs/release-evaluation.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Final research gate", report["normal"]["quality_gate"])
