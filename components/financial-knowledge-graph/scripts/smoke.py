import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="graph-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "financial-knowledge-graph"),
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
        assert result["receipts"]
        graph = call(
            {
                "action": "query",
                "known_at": "2099-01-01T00:00:00Z",
                "effective_at": "2026-06-01T00:00:00Z",
                "alias": "Shared",
                "start": "A",
                "target": "C",
            }
        )
        assert graph["resolution"] == "ambiguous" and [e["id"] for e in graph["paths"][0]] == [
            "ab",
            "bc",
        ]
        error = call({"private_secret": "must-not-leak"}, 2)
        assert "must-not-leak" not in error
    print(
        "PASS: component 9 actual CLI, independent expected outputs, temporal/contract boundary and redacted errors"
    )


if __name__ == "__main__":
    main()
