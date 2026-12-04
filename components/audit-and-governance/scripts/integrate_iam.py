"""Real component 75 HTTP audit stream → component 76 CLI import, using synthetic data."""

import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

from platform_audit.ledger import Ledger


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--iam-project",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "security-and-access-management",
    )
    project = parser.parse_args().iam_project.resolve()
    python = project / ".venv/bin/python"
    server = project / ".venv/bin/platform-iam"
    executable = shutil.which("platform-audit")
    if not python.is_file() or not server.is_file() or not executable:
        raise SystemExit("Sync component 75 and 76 locked environments before running integration")
    with tempfile.TemporaryDirectory(prefix="audit-iam-integration-") as directory:
        root = Path(directory)
        password = secrets.token_urlsafe(32)
        env = {
            **os.environ,
            "IAM_DATABASE": str(root / "iam.db"),
            "IAM_KEY_FILE": str(root / "iam.key"),
            "SYNTHETIC_IAM_PASSWORD": password,
            "AUDIT_DATABASE": str(root / "audit.db"),
            "AUDIT_KEY_FILE": str(root / "audit.key"),
        }
        bootstrap = "import os; from platform_iam.cli import initialize; from platform_iam.config import Settings; initialize(Settings.from_env(), 'admin', os.environ['SYNTHETIC_IAM_PASSWORD'])"
        subprocess.run(  # noqa: S603 — trusted sibling component and fixed code
            [str(python), "-c", bootstrap], env=env, check=True, timeout=10, capture_output=True
        )  # noqa: S603 — trusted sibling component and fixed code
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        opener = build_opener(ProxyHandler({}))

        def request(method, path, payload=None, token=None):
            headers = {"Content-Type": "application/json"}
            if token:
                headers["Authorization"] = f"Bearer {token}"
            req = Request(
                f"http://127.0.0.1:{port}{path}",
                method=method,
                headers=headers,
                data=json.dumps(payload).encode() if payload is not None else None,
            )
            with opener.open(req, timeout=2) as response:  # noqa: S310 — fixed loopback address
                body = response.read()
                return json.loads(body) if body else None

        with subprocess.Popen(  # noqa: S603 — trusted sibling CLI, no shell
            [str(server), "serve", "--port", str(port)],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as process:  # noqa: S603 — trusted sibling CLI
            try:
                for _ in range(100):
                    if process.poll() is not None:
                        raise RuntimeError("IAM server exited before readiness")
                    try:
                        if request("GET", "/health")["status"] == "ok":
                            break
                    except (URLError, TimeoutError):
                        time.sleep(0.05)
                else:
                    raise RuntimeError("IAM readiness timed out")
                token = request(
                    "POST", "/v1/sessions", {"username": "admin", "password": password}
                )["access_token"]
                marker = "synthetic-secret-value-must-not-enter-audit-ledger"
                request("PUT", "/v1/secrets/integration-source", {"value": marker}, token)
                rows = request("GET", "/v1/audit?limit=1000", token=token)
                assert len(rows) >= 3
                ledger = Ledger.initialize(root / "audit.db", root / "audit.key")
                source = root / "iam-events.json"
                source.write_text(json.dumps(rows))
                for iteration in range(2):
                    result = subprocess.run(  # noqa: S603 — trusted installed audit CLI
                        [
                            executable,
                            "import-iam",
                            "--file",
                            str(source),
                            "--instance",
                            "integration",
                        ],
                        env=env,
                        text=True,
                        capture_output=True,
                        timeout=10,
                    )
                    assert result.returncode == 0
                    imported = json.loads(result.stdout)
                    assert all(r["duplicate"] == bool(iteration) for r in imported["receipts"])
                assert ledger.verify()["count"] == len(rows)
                events = ledger.records(component_id=75, limit=1000)
                assert [r["event"]["actor"] for r in events] == [row["actor"] for row in rows]
                assert (
                    marker not in json.dumps(events)
                    and password not in json.dumps(events)
                    and token not in json.dumps(events)
                )
                assert ledger.verify(ledger.checkpoint())["checkpoint_verified"]
                print(
                    f"PASS: real IAM HTTP export → audit CLI import; {len(rows)} source records, exact actor attribution, idempotent retry, credential exclusion, and checkpoint verification"
                )
            finally:
                process.terminate()
                process.wait(timeout=10)


if __name__ == "__main__":
    main()
