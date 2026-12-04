# Verification — local v0.1, 2026-12-03

Tested source commit: `e5900951e9c6d5024003b467b027de6f1d0650d5`. Later evidence/CI-only commits do not change implementation code. Commands below ran against this source tree; [requirements and boundaries](ACCEPTANCE.md) define completion.

| Check | Observed result |
| --- | --- |
| Unit/contract tests | 12 passed |
| Statement coverage | 100.00% (required ≥90%) |
| Ruff lint / format | Passed |
| Actual installed CLI smoke | Passed |
| Local regression benchmark | 7.832 ms / 10000 ms budget |
| Resolved dependency audit | No known vulnerabilities reported at verification time |
| Source archive / wheel build | Passed; MIT expression, license file and owner metadata verified |

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_fundamentals --cov-report=term-missing --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv run pip-audit --skip-editable --format json
uv build
```

Raw evidence: [tests](test-results.txt), [CLI smoke](smoke-results.txt), [benchmark and environment](benchmark.json), [dependency audit](dependency-audit.json), [build](build-results.txt). The benchmark is 100 configured synthetic operations; disclosure operations are idempotent re-ingestion. It is a local regression budget, not institutional throughput.

The suite uses independent expected calculations/annotated synthetic data and boundary failures. Some acquisition/connector error paths use explicit protocol fixtures; they do not prove a successful live source connection. No live market, financial prediction, sentiment generalization or human stress validity is established by software coverage. Dependency checks cannot exclude unknown vulnerabilities. Exact remote Python 3.12/3.13 results are available on the repository's Actions page.
