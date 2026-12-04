import json
import platform
import tempfile
import time
from pathlib import Path

from platform_events.broker import Broker


def main():
    with tempfile.TemporaryDirectory(prefix="events-benchmark-") as d:
        broker = Broker(Path(d) / "events.db")
        broker.topic("facts")
        broker.group("facts", "sum")
        events = [
            {
                "id": str(i),
                "source": "urn:synthetic",
                "type": "amount.recorded",
                "time": "2026-01-01T00:00:00Z",
                "partitionkey": "one",
                "data": {"amount": "0.01", "currency": "USD"},
            }
            for i in range(500)
        ]
        start = time.perf_counter()
        broker.publish("facts", events)
        while True:
            claims = broker.claim("facts", "sum", "worker")
            if not claims:
                break
            broker.reduce_sum(claims[0], amount="amount", keys=["currency"])
        assert broker.inspect("windows")[0]["total"] == "5.00"
        elapsed = (time.perf_counter() - start) * 1000
    result = {
        "component_id": 69,
        "workload": "500 durable publications, leased claims and transactional exact-decimal reductions",
        "operations": 500,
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
