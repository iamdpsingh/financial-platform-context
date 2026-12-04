import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="accountability-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "prediction-accountability-system"),
                    "run",
                    "--file",
                    str(path),
                ],
                env=os.environ.copy(),
                capture_output=True,
                text=True,
                timeout=30,
            )  # noqa: S603 — fixed installed CLI with synthetic temporary input
            assert result.returncode == expected, result.stderr
            return json.loads(result.stdout)["result"] if expected == 0 else result.stderr

        result = call(request)
        assert not result["duplicate"] and call(request)["duplicate"]
        assert (
            call(
                {
                    "action": "score",
                    "known_at": datetime.now(UTC).isoformat(),
                    "outcome_revision_policy": "first",
                }
            )["forecasts"][0]["state"]
            == "pending"
        )
        target = datetime.now(UTC) + timedelta(seconds=1)
        forecast = {**request["forecast"], "id": "short-demo", "target_at": target.isoformat()}
        call({"action": "register", "forecast": forecast})
        outcome = {
            "id": "observed",
            "forecast_id": "short-demo",
            "observed_at": target.isoformat(),
            "available_at": target.isoformat(),
            "value": "11",
            "citation": "synthetic timed CLI outcome",
        }
        call({"action": "outcome", "outcome": outcome}, 2)
        remaining = (target - datetime.now(UTC)).total_seconds()
        time.sleep(max(0, remaining) + 0.05)
        call({"action": "outcome", "outcome": outcome})
        scores = call(
            {
                "action": "score",
                "known_at": datetime.now(UTC).isoformat(),
                "outcome_revision_policy": "first",
            }
        )["forecasts"]
        assert (
            next(s for s in scores if s["forecast"]["id"] == "short-demo")["absolute_error"] == "1"
        )
        error = call({"private_secret": "must-not-leak"}, 2)
        assert "must-not-leak" not in error
    print(
        "PASS: component 66 actual CLI, independent expected outputs, temporal/contract boundary and redacted errors"
    )


if __name__ == "__main__":
    main()
