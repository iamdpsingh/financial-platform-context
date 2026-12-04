"""Small synthetic local regression workload; not production capacity measurement."""

import json
import platform
import tempfile
import time
from pathlib import Path

from platform_lakehouse.contract import make_record
from platform_lakehouse.lake import Lakehouse


def main():
    with tempfile.TemporaryDirectory(prefix="foundation-benchmark-") as d:
        root = Path(d)
        rows = [
            make_record(
                "synthetic",
                str(i),
                "2026-01-01T00:00:00Z",
                "2026-01-02T00:00:00Z",
                {"amount": "0.10"},
                "a" * 64,
                "2026-01-03T00:00:00Z",
            ).model_dump()
            for i in range(500)
        ]
        t = Lakehouse(root / "lake")
        start = time.perf_counter()
        assert t.commit("facts", rows)["rows"] == 500
        assert len(t.query("facts")) == 500
        elapsed = (time.perf_counter() - start) * 1000
    result = {
        "component_id": 70,
        "records": 500,
        "workload": "commit 500 facts to native Parquet and verify/read snapshot",
        "elapsed_ms": round(elapsed, 3),
        "budget_ms": 5000,
        "passed": elapsed < 5000,
        "environment": {
            "python": platform.python_version(),
            "system": platform.system(),
            "architecture": platform.machine(),
        },
    }
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit("Local regression budget exceeded")


if __name__ == "__main__":
    main()
