"""Local synthetic browser fixture runner; no user secrets persisted."""

import hashlib
import json
import os
import secrets
import shutil
import subprocess
import tempfile
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

from platform_command.common import digest
from platform_command.engine import Centre
from platform_command.web import make_server

with tempfile.TemporaryDirectory(prefix="command-centre-browser-") as directory:
    root = Path(directory) / "state"
    s = Centre(root)
    s.handle(
        {
            "action": "configure",
            "id": "config",
            "policies": [{"principal": "reviewer", "components": [48, 55, 59, 60, 63, 78]}],
            "max_age_seconds": 300,
        }
    )
    names = json.loads(Path("examples/catalog.json").read_text())
    when = datetime.now(UTC)
    for n, status, age, payload in [
        (
            48,
            "healthy",
            0,
            {"dataset": "Original synthetic UI fixture", "cash": "779.78", "positions": {"SYN": 2}},
        ),
        (
            55,
            "unavailable",
            0,
            {
                "dataset": "Original synthetic UI fixture",
                "message": "Snapshot source unavailable; retain prior context",
            },
        ),
        (
            59,
            "degraded",
            0,
            {
                "dataset": "Original synthetic UI fixture",
                "kill_latched": True,
                "message": "Simulation admission stopped",
            },
        ),
        (
            60,
            "healthy",
            0,
            {
                "dataset": "Original synthetic UI fixture",
                "cash_residual": "0",
                "inventory_residual": 0,
            },
        ),
        (
            63,
            "healthy",
            3600,
            {
                "dataset": "Original synthetic UI fixture",
                "stressed_nav": "1765",
                "capital_shortfall": "35",
            },
        ),
        (
            78,
            "healthy",
            0,
            {"dataset": "Original synthetic UI fixture", "mode": "Read-only authorized snapshots"},
        ),
    ]:
        s.handle(
            {
                "action": "ingest",
                "id": str(n),
                "snapshot": {
                    "component_id": n,
                    "name": names[str(n)],
                    "observed_at": (when - timedelta(seconds=age)).isoformat(),
                    "status": status,
                    "payload": payload,
                    "source_sha256": digest(payload),
                },
            }
        )
    token = secrets.token_urlsafe(32)
    server = make_server(root, {"reviewer": hashlib.sha256(token.encode()).hexdigest()})
    path = Path(directory) / "browser-auth.json"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(
            {
                "url": f"http://127.0.0.1:{server.server_port}",
                "username": "reviewer",
                "token": token,
            },
            f,
        )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    executable = shutil.which("node")
    if executable is None:
        raise RuntimeError("Node.js required for optional browser QA")
    try:
        subprocess.run(  # noqa: S603 — fixed trusted QA script, absolute executable, no shell
            [
                executable,
                "scripts/browser_check.cjs",
                "--info",
                str(path),
                "--output",
                "docs/images",
            ],
            check=True,
            timeout=120,
        )  # noqa: S603,S607 — fixed trusted Node QA script, no shell
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
