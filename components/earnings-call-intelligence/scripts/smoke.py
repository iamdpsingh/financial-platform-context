import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="transcripts-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            command = [
                str(Path(sys.executable).parent / "earnings-call-intelligence"),
                "run",
                "--file",
                str(path),
            ]
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                command, env=os.environ.copy(), capture_output=True, text=True, timeout=30
            )  # noqa: S603 — fixed installed CLI and temporary synthetic input
            assert result.returncode == expected, result.stderr
            return json.loads(result.stdout)["result"] if expected == 0 else result.stderr

        result = call(request)
        assert (
            len(result["turns"]) == 3
            and result["turns"][0]["positive"] == 3
            and result["turns"][2]["signals"][0]["negated"]
        )
        error = call({"private_secret": "must-not-be-printed"}, 2)
        assert "must-not-be-printed" not in error
    print("PASS: actual component 20 CLI, independent expected values, redacted invalid input" + "")


if __name__ == "__main__":
    main()
