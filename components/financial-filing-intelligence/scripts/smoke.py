import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="filings-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            command = [
                str(Path(sys.executable).parent / "financial-filing-intelligence"),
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
        assert result["facts"] == 13
        again = call(request)
        assert again["duplicate"]
        facts = call({"action": "as-of", "known_at": "2099-01-01T00:00:00Z"})["facts"]
        assert facts[0]["value"] == "1000" and len(facts[0]["citation"]["document_sha256"]) == 64
        error = call({"private_secret": "must-not-be-printed"}, 2)
        assert "must-not-be-printed" not in error
    print(
        "PASS: actual component 17 CLI, independent expected values, redacted invalid input"
        + "; durable source replay/restart verified"
    )


if __name__ == "__main__":
    main()
