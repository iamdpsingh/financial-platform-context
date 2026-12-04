"""Exercise the installed neural training, inference and frozen evaluation CLI."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    executable = Path(sys.executable).parent / "deep-hedging-for-options"
    with tempfile.TemporaryDirectory(prefix="deep-hedging-smoke-") as directory:
        path = Path(directory) / "request.json"

        def call(body, expected=0):
            path.write_text(json.dumps(body))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [str(executable), "run", "--file", str(path)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            assert result.returncode == expected, result.stderr + result.stdout
            return json.loads(result.stdout)

        model = call(
            {"action": "train", "config": {"steps": 8, "hidden": 6}, "epochs": 20, "batch_size": 32}
        )["result"]
        result = call(
            {
                "action": "evaluate",
                "artifact": model,
                "evaluation_seeds": [4000000, 4000001],
                "count": 16,
                "trace": True,
            }
        )["result"]
        assert (
            result["training_disabled"]
            and result["reports"][0]["policies"]["learned"]["terminal_inventory_max"] == 0
        )
        observed = "2026-01-01T00:00:00Z"
        inference = call(
            {
                "action": "hedge",
                "artifact": model,
                "observation": {
                    "spot": 100,
                    "remaining_years": 0.25,
                    "previous_position": 0,
                    "cash": 10,
                    "risk_stopped": False,
                    "observed_at": observed,
                    "available_at": observed,
                    "decision_at": observed,
                },
            }
        )["result"]
        assert not inference["live_routing_allowed"] and abs(inference["target_position"]) <= 2
        call({"action": "evaluate", "artifact": model, "evaluation_seeds": [1001, 4000000]}, 2)
        call({"action": "assess", "artifact": model, "final_seeds": [1, 2]}, 2)
        print(
            "PASS: actual neural training, bounded hedge inference, frozen evaluation, terminal settlement and split/commitment denial"
        )


if __name__ == "__main__":
    main()
