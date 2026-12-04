"""Exercise actual installed training/evaluation CLI, including held-out rejection."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from platform_market_maker.engine import digest


def main():
    executable = Path(sys.executable).parent / "rl-based-market-maker"
    with tempfile.TemporaryDirectory(prefix="rl-market-maker-smoke-") as directory:
        path = Path(directory) / "request.json"

        def call(body, code=0):
            path.write_text(json.dumps(body))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [str(executable), "run", "--file", str(path)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            assert result.returncode == code, result.stderr
            return json.loads(result.stdout)

        artifact = call({"action": "train", "config": {"horizon": 50}, "episodes": 100})["result"]
        assert artifact["training_steps"] == 5000
        result = call(
            {
                "action": "evaluate",
                "artifact": artifact,
                "evaluation_seeds": [200000, 200001],
                "trace": True,
            }
        )["result"]
        assert result["training_disabled"] and result["first_episode"]["inventory"] == 0
        call({"action": "evaluate", "artifact": artifact, "evaluation_seeds": [10, 200000]}, 2)
        dataset = json.loads(Path("examples/replay.json").read_text())
        replay = call(
            {"action": "replay", "artifact": artifact, "dataset": dataset, "latency_events": 1}
        )["result"]
        assert replay["training_disabled"] and all(
            v["inventory"] == 0 for v in replay["policies"].values()
        )
        selection = call(
            {
                "action": "select",
                "config": {"horizon": 5},
                "trials": [{"episodes": 4, "seed": 10, "alpha": 0.1, "gamma": 0}],
                "validation_seeds": [100, 101],
                "final_seed_sha256": digest([500, 501]),
            }
        )["result"]
        gate = call({"action": "assess", "selection": selection, "final_seeds": [500, 501]})[
            "result"
        ]["quality_gate"]
        assert not gate["live_routing_allowed"]
        call({"action": "assess", "selection": selection, "final_seeds": [501, 502]}, 2)
        print(
            "PASS: actual CLI training, frozen held-out evaluation, conservation, replay, selection and leakage/commitment denial"
        )


if __name__ == "__main__":
    main()
