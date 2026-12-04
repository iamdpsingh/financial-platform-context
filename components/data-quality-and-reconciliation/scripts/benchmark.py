"""Small synthetic local regression workload; not production capacity measurement."""

import json
import platform
import tempfile
import time

from platform_quality.checks import validate
from platform_quality.contract import make_record


def main():
    with tempfile.TemporaryDirectory(prefix="foundation-benchmark-") as _d:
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
        start = time.perf_counter()
        assert (
            validate(
                rows, {"columns": {"amount": {"type": "decimal"}}}, as_of="2026-01-04T00:00:00Z"
            )["accepted_count"]
            == 500
        )
        elapsed = (time.perf_counter() - start) * 1000
    result = {
        "component_id": 71,
        "records": 500,
        "workload": "validate hashes, schema and timing for 500 captured facts",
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
