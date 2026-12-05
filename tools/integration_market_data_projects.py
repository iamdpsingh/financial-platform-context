#!/usr/bin/env python3
"""Consume pinned independent research CLIs without sharing writable state.

This is an offline contract scenario, not full-platform or provider qualification.
Only a host-trusted registry/workspace may select executable project code.
"""

import argparse
import hashlib
import json
import os
import re
import selectors
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_OUTPUT = 8_000_000


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode()
    ).hexdigest()


def bounded_run(argv, cwd, timeout=20, max_output=MAX_OUTPUT):
    """Drain both pipes with a shared deadline and byte limit; kill on failure."""
    # Registry and executable paths are validated host configuration, never model/source text.
    process = subprocess.Popen(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)  # noqa: S603
    chunks = {"stdout": bytearray(), "stderr": bytearray()}
    deadline = time.monotonic() + timeout
    try:
        with selectors.DefaultSelector() as selector:
            for name in chunks:
                stream = getattr(process, name)
                os.set_blocking(stream.fileno(), False)
                selector.register(stream, selectors.EVENT_READ, name)
            total = 0
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ValueError("Child process deadline exceeded")
                for key, _ in selector.select(min(remaining, 0.25)):
                    chunk = os.read(key.fileobj.fileno(), 65536)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    total += len(chunk)
                    if total > max_output:
                        raise ValueError("Child process output budget exceeded")
                    chunks[key.data].extend(chunk)
            status = process.wait(timeout=max(0.001, deadline - time.monotonic()))
            return status, chunks["stdout"].decode("utf-8"), chunks["stderr"].decode("utf-8")
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        process.stdout.close()
        process.stderr.close()


def validate_result(result, project, request, policy):
    expected_keys = {
        "schema_version",
        "project_id",
        "engine_version",
        "run_id",
        "input_sha256",
        "policy_sha256",
        "output_sha256",
        "generated_at",
        "as_of",
        "knowledge_mode",
        "source_ids",
        "warnings",
        "data",
    }
    if set(result) != expected_keys:
        raise ValueError("Result fields differ from mdp-result-v1")
    if (
        result["schema_version"] != project.get("output_contract", "mdp-result-v1")
        or result["project_id"] != project["id"]
        or result["engine_version"] != project["version"]
        or result["input_sha256"] != digest(request)
        or result["policy_sha256"] != digest(policy)
        or result["output_sha256"] != digest(result["data"])
        or result["as_of"] != request["as_of"]
        or result["knowledge_mode"] != request["knowledge_mode"]
        or result["source_ids"] != sorted(r["source_id"] for r in request["records"])
        or result["output_sha256"] != project["fixture_output_sha256"]
        or result["run_id"]
        != digest(
            [project["id"], project["version"], digest(request), digest(policy), "researcher"]
        )
    ):
        raise ValueError("Result provenance, version or fixture calculation differs")
    if not isinstance(result["data"], dict) or not isinstance(result["warnings"], list):
        raise ValueError("Malformed research result")


def consume(workspace, registry):
    projects = registry["projects"]
    family = registry["schema_version"]
    expected = {f"MDP-{i:02}" for i in range(1, 9)}
    if family == "fintech-project-registry-v1":
        expected |= {f"QSP-{i:02}" for i in range(1, 5)}
    elif family != "mdp-project-registry-v1":
        raise ValueError("Unsupported standalone registry version")
    if (
        len(projects) != len(expected)
        or {p["id"] for p in projects} != expected
        or len({p["repository_name"] for p in projects}) != len(expected)
    ):
        raise ValueError("Expected exactly the registered independent projects")
    results = []
    for project in projects:
        name = project["repository_name"]
        module = project["module"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) or not re.fullmatch(
            r"[a-z][a-z0-9_]*", module
        ):
            raise ValueError("Untrusted repository/module mapping")
        repo = (workspace / name).resolve()
        if repo.parent != workspace.resolve() or not repo.is_dir():
            raise ValueError("Project folder absent or outside workspace")
        status, head, _ = bounded_run(["git", "rev-parse", "HEAD"], repo)
        if status or head.strip() != project["tested_commit"]:
            raise ValueError("Project checkout does not match tested local commit")
        # Include uncommitted tracked changes and untracked source in integrity checking.
        for relative, expected in project["implementation_files"].items():
            file = (repo / relative).resolve()
            if (
                not file.is_relative_to(repo)
                or hashlib.sha256(file.read_bytes()).hexdigest() != expected
            ):
                raise ValueError("Project implementation integrity differs")
        actual_sources = {str(f.relative_to(repo)) for f in (repo / "src").rglob("*.py")}
        if actual_sources != {p for p in project["implementation_files"] if p.startswith("src/")}:
            raise ValueError("Unregistered source file")
        executable = repo / ".venv/bin/python"
        if not executable.is_file():
            raise ValueError("Install each project with uv sync --locked first")
        request_file = repo / "examples/request.json"
        policy_file = repo / "examples/policy.json"
        request = json.loads(request_file.read_text())
        policy = json.loads(policy_file.read_text())
        if (
            digest(request) != project["fixture_input_sha256"]
            or digest(policy) != project["fixture_policy_sha256"]
        ):
            raise ValueError("Fixture or policy differs from tested manifest")
        argv = [
            str(executable),
            "-m",
            module,
            "run",
            "--file",
            str(request_file),
            "--policy",
            str(policy_file),
            "--principal",
            "researcher",
        ]
        status, stdout, _ = bounded_run(argv, repo)
        if status:
            raise ValueError("Independent project CLI failed")
        result = json.loads(stdout)
        validate_result(result, project, request, policy)
        status, repeated, _ = bounded_run(argv, repo)
        if status or json.loads(repeated)["output_sha256"] != result["output_sha256"]:
            raise ValueError("Repetition changed research output")
        denied = [*argv[:-1], "intruder"]
        status, stdout, stderr = bounded_run(denied, repo)
        if status != 2 or stdout or "REQUEST_REJECTED" not in stderr:
            raise ValueError("Principal denial failed")
        with tempfile.TemporaryDirectory(prefix="mdp-contract-") as temporary:
            early = {**request, "as_of": "2000-01-01T00:00:00Z"}
            early_file = Path(temporary) / "early.json"
            early_file.write_text(json.dumps(early))
            early_argv = argv.copy()
            early_argv[early_argv.index("--file") + 1] = str(early_file)
            status, stdout, stderr = bounded_run(early_argv, repo)
            if status != 2 or stdout or "REQUEST_REJECTED" not in stderr:
                raise ValueError("Future-evidence denial failed")
        results.append(
            {
                "project_id": project["id"],
                "tested_commit": project["tested_commit"],
                "related_component_ids": project["related_component_ids"],
                "result": result,
                "checks": [
                    "real_installed_cli",
                    "fixture_oracle",
                    "repeat",
                    "principal_denial",
                    "future_evidence_denial",
                ],
            }
        )
    return {
        "schema_version": "fintech-bundle-v1"
        if family == "fintech-project-registry-v1"
        else "mdp-bundle-v1",
        "status": "PASS",
        "scope": f"{len(projects)} synthetic offline CLI contract consumers; full semantic workflow acceptance pending",
        "bundle_sha256": digest(
            [(r["project_id"], r["tested_commit"], r["result"]["output_sha256"]) for r in results]
        ),
        "projects": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workspace",
        type=Path,
        required=True,
        help="Host-trusted YANTRIKA directory containing independent repos",
    )
    parser.add_argument(
        "--registry", type=Path, default=ROOT / "standalone-market-data-projects.json"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = consume(args.workspace.resolve(), json.loads(args.registry.read_text()))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    except (ValueError, KeyError, TypeError, OSError, subprocess.TimeoutExpired):
        print(
            json.dumps(
                {
                    "status": "FAIL",
                    "reason": "Contract, source pin, authorization or process gate failed",
                }
            )
        )
        return 1
    print(
        json.dumps(
            {
                "status": "PASS",
                "projects": len(result["projects"]),
                "bundle_sha256": result["bundle_sha256"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
