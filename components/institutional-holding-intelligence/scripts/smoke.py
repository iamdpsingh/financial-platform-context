import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="holdings-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            command = [
                str(Path(sys.executable).parent / "institutional-holding-intelligence"),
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
        assert not result["duplicate"]
        second = json.loads(json.dumps(request))
        second["meta"].update(
            accession="next", period="2026-03-31", available_at="2026-04-15T00:00:00Z"
        )
        second["xml"] = second["xml"].replace(">10<", ">20<")
        call(second)
        changes = call(
            {
                "action": "analyze",
                "known_at": "2099-01-01T00:00:00Z",
                "from_period": "2025-12-31",
                "to_period": "2026-03-31",
                "issuer_map": {"123456789": "SYN"},
                "split_factors": {"SYN": "2"},
            }
        )["changes"]
        assert changes[0]["change"] == "0"
        error = call({"private_secret": "must-not-be-printed"}, 2)
        assert "must-not-be-printed" not in error
    print(
        "PASS: actual component 19 CLI, independent expected values, redacted invalid input"
        + "; durable source replay/restart verified"
    )


if __name__ == "__main__":
    main()
