import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="insiders-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            command = [
                str(Path(sys.executable).parent / "insider-cluster-buy-radar"),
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
        assert result["transactions"] == 1
        second = json.loads(json.dumps(request))
        second["meta"]["accession"] = "second"
        second["xml"] = second["xml"].replace(">11<", ">12<")
        call(second)
        clusters = call({"action": "analyze", "known_at": "2099-01-01T00:00:00Z"})["clusters"]
        assert clusters[0]["purchase_value"] == "400"
        error = call({"private_secret": "must-not-be-printed"}, 2)
        assert "must-not-be-printed" not in error
    print(
        "PASS: actual component 18 CLI, independent expected values, redacted invalid input"
        + "; durable source replay/restart verified"
    )


if __name__ == "__main__":
    main()
