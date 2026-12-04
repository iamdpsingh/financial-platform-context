"""Separate validation-only selection from commitment-bound final assessment."""

import argparse
import json
import platform
from pathlib import Path

from platform_market_maker.cli import run
from platform_market_maker.engine import evaluate
from platform_market_maker.protocol import assess
from platform_market_maker.replay import replay

parser = argparse.ArgumentParser()
parser.add_argument("--phase", choices=["select", "assess"], required=True)
args = parser.parse_args()
if args.phase == "select":
    selected = run(json.loads(Path("examples/release-protocol.json").read_text()))
    Path("docs/selected-policy.json").write_text(json.dumps(selected, indent=2) + "\n")
    print("Frozen selection", selected["sha256"], "trial", selected["selected_index"])
else:
    selected = json.loads(Path("docs/selected-policy.json").read_text())
    final = json.loads(Path("examples/final-seeds.json").read_text())
    result = {
        "python": platform.python_version(),
        "selection_sha256": selected["sha256"],
        "normal": assess(selected, final),
        "stresses": [],
    }
    for i, scenario in enumerate(
        [{"drift": -1, "toxicity": 1}, {"drift": 1, "toxicity": 1}, {"liquidity": 0.1}]
    ):
        result["stresses"].append(
            evaluate(
                selected["selected_artifact"],
                list(range(4000000 + 100 * i, 4000100 + 100 * i)),
                scenario=scenario,
            )
        )
    result["replay"] = replay(
        selected["selected_artifact"],
        json.loads(Path("examples/replay.json").read_text()),
        trace=True,
    )
    Path("docs/release-evaluation.json").write_text(json.dumps(result, indent=2) + "\n")
    print("Final research gate", result["normal"]["quality_gate"])
