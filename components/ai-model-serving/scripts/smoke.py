"""Actual model CLI and authenticated loopback inference server with temporary data."""

import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

from train_example import train


def main():
    executable = shutil.which("ai-model-serving")
    assert executable
    with tempfile.TemporaryDirectory(prefix="model-smoke-") as directory:
        root = Path(directory)
        env = {**os.environ, "MODEL_ROOT": str(root / "models")}

        def run(*args, expected=0):
            result = subprocess.run(  # noqa: S603 — trusted installed local component, no shell
                [executable, *args], env=env, text=True, capture_output=True, timeout=10
            )
            assert result.returncode == expected, result.stderr
            return json.loads(result.stdout) if result.stdout else None

        assert run("init")["initialized"]
        for version, slope in [("v1", 2), ("v2", 3)]:
            path = root / (version + ".json")
            path.write_text(json.dumps(train(version, slope)))
            run("register", "--file", str(path))
        run("deploy", "--name", "signal", "--version", "v1")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        token = (root / "models/api.key").read_text()
        opener = build_opener(ProxyHandler({}))

        def request(path, payload=None, authorized=True):
            headers = {"Content-Type": "application/json"}
            if authorized:
                headers["Authorization"] = "Bearer " + token
            req = Request(
                f"http://127.0.0.1:{port}" + path,
                headers=headers,
                data=json.dumps(payload).encode() if payload is not None else None,
            )
            with opener.open(req, timeout=2) as response:  # noqa: S310 — fixed loopback address
                return json.loads(response.read())

        with subprocess.Popen(  # noqa: S603 — installed component CLI, loopback only
            [executable, "serve", "--port", str(port)],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as process:
            try:
                for _ in range(100):
                    if process.poll() is not None:
                        raise RuntimeError("Model service exited")
                    try:
                        if request("/health", authorized=False)["status"] == "ok":
                            break
                    except (URLError, TimeoutError):
                        time.sleep(0.05)
                else:
                    raise RuntimeError("Model service readiness timed out")
                try:
                    request("/metrics", authorized=False)
                    raise AssertionError("unauthorized request accepted")
                except HTTPError as exc:
                    assert exc.code == 401
                first = request("/v1/predict/signal", {"request_id": "first", "rows": [{"x": 3}]})
                assert first["outputs"] == [{"value": 7.0}]
                run("deploy", "--name", "signal", "--version", "v2", "--expected-revision", "1")
                assert request("/v1/predict/signal", {"request_id": "second", "rows": [{"x": 3}]})[
                    "outputs"
                ] == [{"value": 10.0}]
                run("rollback", "--name", "signal", "--expected-revision", "2")
                assert request("/v1/predict/signal", {"request_id": "third", "rows": [{"x": 3}]})[
                    "outputs"
                ] == [{"value": 7.0}]
                assert (
                    request("/v1/predict/signal", {"request_id": "second", "rows": [{"x": 3}]})[
                        "version"
                    ]
                    == "v2"
                )
            finally:
                process.terminate()
                process.wait(timeout=10)
    print(
        "PASS: actual fitted synthetic models, CLI artifact registration/deployment, authenticated HTTP predictions, safe rollback and idempotent receipt pinning"
    )


if __name__ == "__main__":
    main()
