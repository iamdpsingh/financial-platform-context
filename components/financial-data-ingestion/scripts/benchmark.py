"""Small synthetic local regression workload; not production capacity measurement."""

import json
import platform
import tempfile
import time
from pathlib import Path

from platform_ingestion.ingest import Ingestor


def main():
    with tempfile.TemporaryDirectory(prefix="foundation-benchmark-") as d:
        root = Path(d)
        t = Ingestor(root / "ingest", clock=lambda: "2026-01-03T00:00:00Z")
        data = "\n".join(
            json.dumps(
                {
                    "id": str(i),
                    "amount": "0.10",
                    "event_time": "2026-01-01T00:00:00Z",
                    "available_at": "2026-01-02T00:00:00Z",
                }
            )
            for i in range(500)
        ).encode()
        start = time.perf_counter()
        assert t.ingest({"name": "synthetic"}, data)["inserted"] == 500
        assert len(t.records()) == 500
        elapsed = (time.perf_counter() - start) * 1000
    result = {
        "component_id": 68,
        "records": 500,
        "workload": "capture, normalize and export 500 records",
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
