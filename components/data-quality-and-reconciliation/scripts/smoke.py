"""Exercise the installed CLI against isolated synthetic data, leaving no service/data behind."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from platform_quality.contract import make_record


def main():
    executable = shutil.which("data-quality-and-reconciliation")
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

        rows = [
            make_record(
                "synthetic",
                str(i),
                "2026-01-01T00:00:00Z",
                "2026-01-02T00:00:00Z",
                {"id": str(i), "amount": amount, "currency": "USD"},
                "a" * 64,
                "2026-01-03T00:00:00Z",
            ).model_dump()
            for i, amount in enumerate(["0.10", "0.20"])
        ]
        records = write("records.json", rows)
        rules = write(
            "rules.json",
            {
                "columns": {
                    "id": {"type": "string"},
                    "amount": {"type": "decimal"},
                    "currency": {"type": "string"},
                },
                "unique_by": ["id"],
            },
        )
        assert json.loads(
            run(
                "validate",
                "--records",
                records,
                "--rules",
                rules,
                "--as-of",
                "2026-01-04T00:00:00Z",
            )
        )["passed"]
        totals = write(
            "totals.json",
            {
                "amount": "amount",
                "group_by": ["currency"],
                "expected": [{"currency": "USD", "amount": "0.30"}],
            },
        )
        assert json.loads(run("reconcile", "--records", records, "--rules", totals))["passed"]
        rows[0]["payload"]["amount"] = "forged"
        records = write("records.json", rows)
        assert not json.loads(
            run(
                "validate",
                "--records",
                records,
                "--rules",
                rules,
                "--as-of",
                "2026-01-04T00:00:00Z",
                expected=1,
            )
        )["passed"]
    print(
        "PASS: real quality gate, exact 0.10+0.20 reconciliation and nonzero failure on forged data"
    )


if __name__ == "__main__":
    main()
