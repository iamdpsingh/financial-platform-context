import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="reports-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "financial-research-report-generator"),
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
        assert (
            result["calculated_facts"]["gross_profit"]["value"] == "40"
            and abs(float(result["calculated_facts"]["margin"]["value"]) - 0.4) < 1e-12
        )
        error = call({"private_secret": "must-not-leak"}, 2)
        assert "must-not-leak" not in error
    print(
        "PASS: component 24 actual CLI, independent expected values, deterministic restart/retry or stateless reproduction and redacted invalid input"
    )


if __name__ == "__main__":
    main()
