import json
import platform
import tempfile
import time
from pathlib import Path

from train_example import train

from platform_models.service import Registry


def main():
    with tempfile.TemporaryDirectory(prefix="model-benchmark-") as d:
        registry = Registry(Path(d) / "models")
        registry.register(train())
        registry.deploy("signal", "v1")
        start = time.perf_counter()
        for i in range(100):
            result = registry.predict(
                "signal", {"request_id": f"benchmark-{i}", "rows": [{"x": 3.0}]}
            )
            assert result["outputs"] == [{"value": 7.0}]
        elapsed = (time.perf_counter() - start) * 1000
    result = {
        "component_id": 73,
        "workload": "100 artifact-verified, idempotent synthetic model inference requests with persisted receipts",
        "operations": 100,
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
        raise SystemExit("Local budget exceeded")


if __name__ == "__main__":
    main()
