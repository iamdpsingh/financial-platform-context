# Verification — local v0.1, 2026-12-03

Tested source: `f4924018382f3db769b35f30db70d4c99d18e924`. Subsequent evidence/CI-only commits do not change runtime source, tests or dependencies. [Acceptance gate](ACCEPTANCE.md) and [specification](SPECIFICATION.md) define this bounded release.

| Check | Observed result |
| --- | --- |
| Unit/contract tests | 8 passed |
| Statement coverage | 99.22% (required ≥90%) |
| Locked Ruff lint/format | Passed |
| Actual installed CLI smoke | Passed |
| 100 synthetic operations | 43.857 ms / 10000 ms budget |
| Resolved dependency audit | No known vulnerabilities reported at verification time |
| Source/wheel builds | Passed; MIT license file/expression and owner metadata verified |

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_accountability --cov-report=term-missing --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv run pip-audit --skip-editable --format json
uv build
```

Raw evidence: [tests](test-results.txt), [CLI smoke](smoke-results.txt), [benchmark/environment](benchmark.json), [audit JSON](dependency-audit.json), [original audit output](dependency-audit-results.txt), [build](build-results.txt), [lint](lint-results.txt), [format](format-results.txt). Journal benchmarks measure exact idempotent replay, not sustained ingestion capacity. The 10,000 ms budget was defined before measurement.

Synthetic annotations and independent calculations verify software invariants and error boundaries. Statement coverage is not branch coverage, security certification, factual truth, causal identification, calibrated forecasting or financial predictive validity. No third-party dataset/API coverage or trading profitability is established. Audits do not exclude unknown vulnerabilities. GitHub Actions repeats locked checks on Python 3.12/3.13; consult Actions for exact commit results.

## Actual forty-component verification

[Raw local integration](integration-results.txt) and [pinned sibling revisions](integration-versions.json). Reproduce with every sibling synced at its recorded revision:

```sh
uv run python scripts/integration_intelligence.py --workspace ..
```

The integration runs actual installed CLIs for the new twenty and invokes the prior twenty-component workflow. It connects actual-capture macro vintages to baseline forecasts and actual-time preregistration/matured scoring, policy rates to option prices/IV, cited news to annotated corroboration, graph/supply paths to explicit scenario coefficients, normalized returns to causal rule labels and actual component 20 cited lexical scores to sentiment aggregation. It also checks FX, inflation, country comparability, aggregate alternative-data coverage, geopolitical/regulatory state and mass conservation. Synthetic annotations/scenarios remain synthetic; the workflow is not a calibrated truth, causal or forecast model. CI pins the other 39 public repositories and runs the same scenarios after its Python matrix.
