"""Real CLI smoke test, including a deliberately corrupted temporary ledger."""

import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
from pathlib import Path


def main():
    executable = shutil.which("platform-audit")
    assert executable
    with tempfile.TemporaryDirectory(prefix="audit-smoke-") as directory:
        root = Path(directory)
        env = {
            **os.environ,
            "AUDIT_DATABASE": str(root / "audit.db"),
            "AUDIT_KEY_FILE": str(root / "audit.key"),
        }

        def run(*args, payload=None, expected=0):
            result = subprocess.run(  # noqa: S603 — trusted installed local CLI, no shell
                [executable, *args],
                input=json.dumps(payload) if payload is not None else None,
                text=True,
                capture_output=True,
                env=env,
                timeout=10,
            )
            assert result.returncode == expected
            return json.loads(result.stdout) if result.stdout else None

        assert run("init")["initialized"]
        base = {
            "component_id": 76,
            "actor": "synthetic-researcher",
            "action": "record",
            "resource": "synthetic-dataset",
            "occurred_at": "2026-12-03T00:00:00Z",
        }
        events = [
            {
                **base,
                "event_id": "root",
                "kind": "research",
                "outputs": [{"id": "raw", "version": "v1"}],
            },
            {
                **base,
                "event_id": "derived",
                "kind": "lineage",
                "inputs": [{"id": "raw", "version": "v1"}],
                "outputs": [{"id": "clean", "version": "v1"}],
            },
            {
                **base,
                "event_id": "review",
                "kind": "decision",
                "decision": "approved",
                "rationale": "Synthetic smoke-test approval",
            },
        ]
        assert len(run("append", payload=events)) == 3
        assert run("append", payload=events)[0]["duplicate"]
        assert run("query", "--kind", "decision")[0]["event"]["decision"] == "approved"
        assert len(run("lineage", "--entity", "clean", "--version", "v1")["edges"]) == 1
        checkpoint = root / "checkpoint.json"
        checkpoint.write_text(json.dumps(run("checkpoint")))
        assert run("verify", "--checkpoint", str(checkpoint))["count"] == 3
        with sqlite3.connect(root / "audit.db") as db:
            db.execute("DELETE FROM events WHERE seq=3")
        assert run("verify")["count"] == 2
        run("verify", "--checkpoint", str(checkpoint), expected=2)
        print(
            "PASS: real CLI init, append, duplicate retry, decision history, lineage, checkpoint verification, and anchored tail-deletion detection"
        )


if __name__ == "__main__":
    main()
