"""Verify implemented component folders in the consolidated repository."""

import argparse
import concurrent.futures
import json
import os
import re
import shlex
import subprocess
import time
from pathlib import Path


def execute(command, cwd, env=None, timeout=180):
    return subprocess.run(  # noqa: S603 — fixed trusted test tools, no shell
        command, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout
    )  # noqa: S603 — fixed tools and trusted pinned component test commands, never a shell


def verify_project(slug, project, expected, version, output, allow_dirty=False):
    evidence = output / slug
    evidence.mkdir(parents=True, exist_ok=True)
    revision = execute(["git", "rev-parse", "HEAD"], project)
    head = revision.stdout.strip()
    if revision.returncode or not re.fullmatch(r"[0-9a-f]{40}", head):
        return {
            "slug": slug,
            "source": head,
            "passed": False,
            "error": "Git source identity required",
        }
    dirty = ""  # Root checkout cleanliness is checked once before parallel runs.
    workflow = (project / ".github/workflows/ci.yml").read_text()
    match = re.search(r"- run: (uv run pytest[^\n]+)", workflow)
    if match is None:
        return {
            "slug": slug,
            "source": head,
            "passed": False,
            "error": "Missing declared suite gate",
        }
    environment = {
        **os.environ,
        "UV_PYTHON": version,
        "UV_PROJECT_ENVIRONMENT": str(output / "environments" / slug),
        "COVERAGE_FILE": str(evidence / "coverage.sqlite"),
    }
    steps = [
        ("sync", ["uv", "sync", "--locked", "--python", version]),
        ("lint", ["uv", "run", "ruff", "check", "."]),
        ("format", ["uv", "run", "ruff", "format", "--check", "."]),
        ("tests", shlex.split(match.group(1))),
        ("smoke", ["uv", "run", "python", "scripts/smoke.py"]),
    ]
    if (project / "scripts/benchmark.py").exists():
        steps.append(("benchmark", ["uv", "run", "python", "scripts/benchmark.py"]))
    steps.extend(
        [
            ("audit", ["uv", "run", "pip-audit", "--skip-editable", "--format", "json"]),
            ("build", ["uv", "build", "--out-dir", str(evidence / "build")]),
        ]
    )
    checks = []
    for name, command in steps:
        started = time.monotonic()
        try:
            result = execute(command, project, environment)
            code, stdout, stderr = result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            code, stdout, stderr = 124, "", "Check exceeded its 180-second bound"
        (evidence / (name + ".stdout.txt")).write_text(stdout)
        (evidence / (name + ".stderr.txt")).write_text(stderr)
        check = {
            "name": name,
            "command": command,
            "exit_code": code,
            "seconds": round(time.monotonic() - started, 3),
        }
        if name == "tests":
            count = re.search(r"(\d+) passed", stdout)
            coverage = re.search(r"Total coverage: ([\d.]+)%", stdout)
            check.update(
                passed_tests=int(count.group(1)) if count else None,
                coverage=coverage.group(1) if coverage else None,
            )
        checks.append(check)
        if name == "sync" and code:
            break
    report = {
        "slug": slug,
        "source": head,
        "python": version,
        "dirty_preview": bool(dirty),
        "checks": checks,
        "passed": all(c["exit_code"] == 0 for c in checks),
    }
    (evidence / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description="Consolidated component quality gates")
    parser.add_argument(
        "--workspace",
        type=Path,
        help="Compatibility option; canonical catalog is adjacent to this tool",
    )
    parser.add_argument("--python", choices=["3.12", "3.13"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    parser.add_argument(
        "--allow-dirty",
        action="store_true",
        help="Explicit local preview; never a clean-source release assertion",
    )
    parser.add_argument(
        "--ids",
        type=str,
        default="",
        help="Optional comma-separated component IDs to verify (e.g. 68,69,70)",
    )
    parser.add_argument(
        "--slugs",
        type=str,
        default="",
        help="Optional comma-separated component slugs to verify",
    )
    args = parser.parse_args()
    own = Path(__file__).resolve().parents[1]
    catalog = json.loads((own / "components.json").read_text())
    if len(catalog) != 80 or {r["id"] for r in catalog} != set(range(1, 81)):
        raise SystemExit("Exactly component IDs 01–80 required")
    selected_ids = (
        {int(part.strip()) for part in args.ids.split(",") if part.strip()} if args.ids else None
    )
    selected_slugs = (
        {part.strip() for part in args.slugs.split(",") if part.strip()} if args.slugs else None
    )
    status = execute(["git", "status", "--porcelain"], own)
    if status.returncode or status.stdout.strip() and not args.allow_dirty:
        raise SystemExit("Clean consolidated checkout required; --allow-dirty is a preview only")
    output = args.output.resolve()
    pending = [r["id"] for r in catalog if r.get("status") == "not_started"]
    projects = []
    for row in catalog:
        if row["id"] in pending:
            continue
        if selected_ids is not None and row["id"] not in selected_ids:
            continue
        if selected_slugs is not None and row["slug"] not in selected_slugs:
            continue
        slug = row["slug"]
        if (
            not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
            or row["path"] != "components/" + slug
        ):
            raise SystemExit("Invalid component path")
        projects.append((slug, own / row["path"], None))
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [
            pool.submit(verify_project, slug, project, sha, args.python, output, args.allow_dirty)
            for slug, project, sha in projects
        ]
        for future in concurrent.futures.as_completed(futures):
            report = future.result()
            results.append(report)
            print(
                json.dumps(
                    {
                        "slug": report["slug"],
                        "passed": report["passed"],
                        "failures": [c["name"] for c in report.get("checks", []) if c["exit_code"]],
                    }
                ),
                flush=True,
            )
    summary = {
        "python": args.python,
        "projects": len(results),
        "pending_component_ids": pending,
        "dirty_preview": bool(status.stdout.strip()),
        "passed": all(r["passed"] for r in results),
        "test_count": sum(
            c.get("passed_tests") or 0
            for r in results
            for c in r.get("checks", [])
            if c["name"] == "tests"
        ),
        "components": sorted(results, key=lambda r: r["slug"]),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    if not summary["passed"]:
        raise SystemExit("One or more component gates failed; inspect the recorded raw results")
    print(
        f"PASS: all {len(results)} component gates, {summary['test_count']} tests, Python {args.python}"
    )


if __name__ == "__main__":
    main()
