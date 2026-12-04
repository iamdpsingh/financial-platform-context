"""Exercise durable broker/window/replay behavior through separate actual CLI processes."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def main():
    executable = shutil.which("real-time-event-processing")
    assert executable
    with tempfile.TemporaryDirectory(prefix="events-smoke-") as directory:
        root = Path(directory)
        env = {**os.environ, "EVENT_DATABASE": str(root / "events.db")}

        def run(*args):
            result = subprocess.run(  # noqa: S603 — trusted installed component executable, no shell
                [executable, *args], env=env, capture_output=True, text=True, timeout=10
            )
            assert result.returncode == 0, result.stderr
            return json.loads(result.stdout)

        def write(name, value):
            path = root / name
            path.write_text(json.dumps(value))
            return str(path)

        run("topic")
        events = [
            {
                "id": str(i),
                "source": "urn:synthetic",
                "type": "amount.recorded",
                "time": ts,
                "partitionkey": "one-account",
                "data": {"amount": amount, "currency": "USD"},
            }
            for i, (ts, amount) in enumerate(
                [
                    ("2026-01-01T00:01:00Z", "0.10"),
                    ("2026-01-01T00:01:40Z", "0.20"),
                    ("2026-01-01T00:03:00Z", "1.00"),
                    ("2026-01-01T00:01:00Z", "999"),
                ]
            )
        ]
        source = write("events.json", events)
        assert len(run("publish", "--file", source)) == 4
        assert all(r["duplicate"] for r in run("publish", "--file", source))
        config = write(
            "reducer.json",
            {"amount": "amount", "keys": ["currency"], "width_seconds": 60, "lateness_seconds": 30},
        )
        for group in ["processor", "replay"]:
            run("group", "--group", group)
            for _ in events:
                run("reduce", "--group", group, "--file", config)
            assert run("claim", "--group", group) == []
            windows = run("inspect", "--group", group, "--kind", "windows")
            assert next(w for w in windows if w["total"] == "0.30")["closed"]
            assert (
                run("inspect", "--group", group, "--kind", "dead_letters")[0]["reason"]
                == "late_event"
            )
    print(
        "PASS: actual CLI persistence, duplicate publish, exact event-time window sums, late-event quarantine and independent replay"
    )


if __name__ == "__main__":
    main()
