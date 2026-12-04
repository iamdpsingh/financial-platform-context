import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="macro-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "macroeconomic-intelligence"),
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
        assert len(result["receipts"]) == 6
        queried = call(
            {
                "action": "as-of",
                "series": "SYN",
                "known_at": "2099-01-01T00:00:00Z",
                "aggregation": "mean",
                "expected_periods": [r["payload"]["period"] for r in request["records"]],
            }
        )
        assert float(queried["aggregate"]) == 35
        error = call({"private_secret": "must-not-leak"}, 2)
        assert "must-not-leak" not in error
    print(
        "PASS: component 10 actual CLI, independent expected outputs, temporal/contract boundary and redacted errors"
    )


if __name__ == "__main__":
    main()
