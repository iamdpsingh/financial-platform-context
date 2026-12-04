"""Exercise the installed CLI against isolated synthetic data, leaving no service/data behind."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def main():
    executable = shutil.which("financial-data-ingestion")
    assert executable
    with tempfile.TemporaryDirectory(prefix="foundation-smoke-") as directory:
        root = Path(directory)
        env = {
            **os.environ,
            "TELEMETRY_DATABASE": str(root / "telemetry.db"),
            "INGESTION_ROOT": str(root / "ingestion"),
            "LAKEHOUSE_ROOT": str(root / "lake"),
            "POINT_IN_TIME_DATABASE": str(root / "pit.db"),
        }

        def run(*args, expected=0):
            result = subprocess.run(  # noqa: S603 — trusted installed project CLI; no shell
                [executable, *args], env=env, text=True, capture_output=True, timeout=15
            )
            assert result.returncode == expected, result.stderr
            return result.stdout

        def write(name, value):
            path = root / name
            path.write_text(json.dumps(value))
            return str(path)

        config = write("config.json", {"name": "synthetic"})
        source = root / "input.ndjson"
        rows = [
            {
                "id": str(i),
                "amount": "0.10",
                "event_time": "2026-01-01T00:00:00Z",
                "available_at": "2026-01-02T00:00:00Z",
            }
            for i in range(2)
        ]
        source.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot-json")
        assert not json.loads(
            run(
                "ingest",
                "--config",
                config,
                "--file",
                str(source),
                "--batch-size",
                "1",
                "--max-batches",
                "1",
            )
        )["complete"]
        assert json.loads(run("ingest", "--config", config, "--file", str(source)))["complete"]
        assert len(json.loads(run("records"))) == 2
        assert len(json.loads(run("quarantine"))) == 1
        assert json.loads(run("ingest", "--config", config, "--file", str(source)))["inserted"] == 0
    print("PASS: real raw capture, interrupted/resumed batches, retry deduplication and quarantine")


if __name__ == "__main__":
    main()
