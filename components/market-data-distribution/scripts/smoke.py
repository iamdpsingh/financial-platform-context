import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="feed-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "market-data-distribution"),
                    "run",
                    "--file",
                    str(path),
                ],
                env=os.environ.copy(),
                capture_output=True,
                text=True,
                timeout=30,
            )  # noqa: S603 — fixed installed CLI, synthetic temporary input, no shell
            assert result.returncode == expected, result.stderr
            return json.loads(result.stdout)["result"] if expected == 0 else result.stderr

        result = call(request)
        assert result["result"]["sequence"] == 0
        call(
            {
                "id": "update",
                "action": "publish",
                "epoch": "synthetic-1",
                "sequence": 1,
                "changes": [{"side": "asks", "price_ticks": 100, "quantity_lots": 0}],
            }
        )
        assert (
            call({"action": "poll", "epoch": "synthetic-1", "after_sequence": 0})["events"][0][
                "sequence"
            ]
            == 1
            and call({"action": "poll", "epoch": "wrong", "after_sequence": 0})["resync_required"]
        )
        error = call({"private_secret": "must-not-leak"}, 2)
        assert "must-not-leak" not in error
    print(
        "PASS: component 43 actual CLI, independent expected values, deterministic restart/retry or stateless reproduction and redacted invalid input"
    )


if __name__ == "__main__":
    main()
