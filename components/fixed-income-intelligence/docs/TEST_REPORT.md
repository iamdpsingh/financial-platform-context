# Verification — local v0.1, 2026-12-03

Tested source commit: `c2a7876fc8e0d8adbfc153f7622c89e65e192411`. Later evidence/CI-only commits do not change implementation code. Commands below ran against this source tree; [requirements and boundaries](ACCEPTANCE.md) define completion.

| Check | Observed result |
| --- | --- |
| Unit/contract tests | 14 passed |
| Statement coverage | 98.95% (required ≥90%) |
| Ruff lint / format | Passed |
| Actual installed CLI smoke | Passed |
| Local regression benchmark | 1.851 ms / 10000 ms budget |
| Resolved dependency audit | No known vulnerabilities reported at verification time |
| Source archive / wheel build | Passed; MIT expression, license file and owner metadata verified |

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_bonds --cov-report=term-missing --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv run pip-audit --skip-editable --format json
uv build
```

Raw evidence: [tests](test-results.txt), [CLI smoke](smoke-results.txt), [benchmark and environment](benchmark.json), [dependency audit](dependency-audit.json), [build](build-results.txt). The benchmark is 100 configured synthetic operations; disclosure operations are idempotent re-ingestion. It is a local regression budget, not institutional throughput.

The suite uses independent expected calculations/annotated synthetic data and boundary failures. Some acquisition/connector error paths use explicit protocol fixtures; they do not prove a successful live source connection. No live market, financial prediction, sentiment generalization or human stress validity is established by software coverage. Dependency checks cannot exclude unknown vulnerabilities. Exact remote Python 3.12/3.13 results are available on the repository's Actions page.

## Actual twenty-component workflow

[Raw local integration](integration-results.txt), [pinned sibling versions](integration-versions.json). Run `uv run python scripts/integration_research.py --workspace ..` with all sibling repositories synced. The test executes actual installed CLIs and invokes the prior ten-component foundation integration. It maps cited filing facts to as-of statement calculations and explicit FCFF DCF assumptions, checks amendment isolation, clusters/holdings, cited transcript text with manually aligned PCM measurements, equity actions/returns, commodity rolls and bond price/yield roundtrips. The integration makes no stress-classifier or investment-validity claim. CI pins all 19 siblings and repeats the full test.
