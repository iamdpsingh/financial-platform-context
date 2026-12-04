"""Predeclared small local audit workload; not a production capacity test."""

import json
import platform
import statistics
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from platform_audit.ledger import Ledger
from platform_audit.models import Event


def main():
    with tempfile.TemporaryDirectory(prefix="audit-benchmark-") as directory:
        root = Path(directory)
        ledger = Ledger.initialize(root / "audit.db", root / "audit.key")
        events = [
            Event(
                event_id=f"event-{i}",
                component_id=76,
                kind="audit",
                actor="synthetic-actor",
                action="record",
                resource="synthetic-dataset",
                occurred_at=datetime(2026, 12, 3, tzinfo=UTC),
            )
            for i in range(1000)
        ]
        start = time.perf_counter()
        assert len(ledger.append(events)) == 1000
        append_ms = (time.perf_counter() - start) * 1000
        samples = []
        for _ in range(20):
            start = time.perf_counter()
            assert ledger.verify()["count"] == 1000
            samples.append((time.perf_counter() - start) * 1000)
        checkpoint = ledger.checkpoint()
        assert ledger.verify(checkpoint)["checkpoint_verified"]
    p95 = sorted(samples)[18]
    result = {
        "environment": {
            "python": platform.python_version(),
            "system": platform.system(),
            "architecture": platform.machine(),
        },
        "scope": "temporary local SQLite; 1000 synthetic audit events; 1 atomic append batch and 20 full-chain verifications; actual HMAC-SHA256",
        "batch_append_ms": round(append_ms, 3),
        "batch_append_budget_ms": 5000,
        "verify_median_ms": round(statistics.median(samples), 3),
        "verify_p95_ms": round(p95, 3),
        "verify_p95_budget_ms": 1000,
        "passed": append_ms < 5000 and p95 < 1000,
    }
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit("Local regression budget exceeded")


if __name__ == "__main__":
    main()
