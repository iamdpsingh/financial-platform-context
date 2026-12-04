import json
import platform
import tempfile
import time
from pathlib import Path

from demo_support import prepare

from platform_accountability.engine import analyze


def main():
    with tempfile.TemporaryDirectory(prefix="accountability-benchmark-") as directory:
        request = prepare(Path(directory))
        start = time.perf_counter()
        for _ in range(100):
            analyze(request)
        elapsed = (time.perf_counter() - start) * 1000
    report = {
        "component_id": 66,
        "workload": "100 deterministic synthetic example operations; journal operations use exact idempotent replay",
        "operations": 100,
        "elapsed_ms": round(elapsed, 3),
        "budget_ms": 10000,
        "passed": elapsed < 10000,
        "environment": {
            "python": platform.python_version(),
            "system": platform.system(),
            "architecture": platform.machine(),
        },
    }
    print(json.dumps(report, indent=2))
    if not report["passed"]:
        raise SystemExit("Local regression budget exceeded")


if __name__ == "__main__":
    main()
