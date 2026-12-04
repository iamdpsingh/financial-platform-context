import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="impact-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "global-event-impact-engine"),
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
        assert (
            abs(float(result["scenarios"][0]["hypothetical_response"]) + 0.05) < 1e-12
            and result["scenarios"][0]["status"] == "unvalidated_hypothesis"
        )
        error = call({"private_secret": "must-not-leak"}, 2)
        assert "must-not-leak" not in error
    print(
        "PASS: component 3 actual CLI, independent expected outputs, temporal/contract boundary and redacted errors"
    )


if __name__ == "__main__":
    main()
