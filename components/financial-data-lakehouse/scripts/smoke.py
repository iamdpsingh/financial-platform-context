"""Exercise the installed CLI against isolated synthetic data, leaving no service/data behind."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from platform_lakehouse.contract import make_record


def main():
    executable = shutil.which("financial-data-lakehouse")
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

        def row(i):
            return make_record(
                "synthetic",
                str(i),
                "2026-01-01T00:00:00Z",
                "2026-01-02T00:00:00Z",
                {"amount": "0.10"},
                "a" * 64,
                "2026-01-03T00:00:00Z",
            ).model_dump()

        assert json.loads(run("append", "--file", write("first.json", [row(1)])))["version"] == 1
        assert json.loads(run("append", "--file", write("second.json", [row(2)])))["version"] == 2
        assert len(json.loads(run("query", "--version", "1"))) == 1
        assert len(json.loads(run("query"))) == 2
        assert json.loads(run("compact"))["rows"] == 2
        assert len(json.loads(run("query"))) == 2
        assert json.loads(run("orphans")) == []
    print("PASS: real Parquet commits, time travel, compaction and retained snapshot reads")


if __name__ == "__main__":
    main()
