import json
import os
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="enforcement-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "automated-risk-enforcement"),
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
        assert result["result"]["configured"]
        call({"id": "health", "action": "health", "connected": True})
        now = datetime.now(UTC).isoformat()
        call(
            {
                "id": "risk",
                "action": "risk_update",
                "risk": {
                    "equity": "1000",
                    "peak_equity": "1000",
                    "positions": [],
                    "timestamp": now,
                },
            }
        )
        order = {
            "id": "reserve",
            "action": "reserve",
            "order": {
                "order_id": "o1",
                "symbol": "SYN",
                "side": "buy",
                "quantity": "10",
                "quote": {"price": "100", "timestamp": now, "available_at": now},
                "route": "simulation",
            },
        }
        assert call(order)["result"]["approved"] and call(order)["duplicate"]
        call({"id": "kill", "action": "kill", "reason": "synthetic stop"})
        denied = {**order, "id": "denied", "order": {**order["order"], "order_id": "o2"}}
        assert not call(denied)["result"]["approved"]
        error = call({"private_secret": "must-not-leak"}, 2)
        assert "must-not-leak" not in error
    print(
        "PASS: component 59 actual CLI, independent expected values, deterministic restart/retry or stateless reproduction and redacted invalid input"
    )


if __name__ == "__main__":
    main()
