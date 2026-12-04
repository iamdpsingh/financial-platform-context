# Verification — local v0.1, 2026-12-03

Tested source: `7657bd5496d26fa87b709a13371089489fdb64eb`. Subsequent evidence/CI-only commits do not change runtime source, tests or dependencies. [Acceptance gate](ACCEPTANCE.md) and [specification](SPECIFICATION.md) define this bounded release.

| Check | Observed result |
| --- | --- |
| Unit/contract tests | 10 passed |
| Statement coverage | 100.00% (required ≥90%) |
| Locked Ruff lint/format | Passed |
| Actual installed CLI smoke | Passed |
| 100 synthetic operations | 1.987 ms / 15000 ms budget |
| Resolved dependency audit | No known vulnerabilities reported at verification time |
| Source/wheel builds | Passed; MIT license file/expression and owner metadata verified |

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_propfirm --cov-report=term-missing --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv run pip-audit --skip-editable --format json
uv build
```

Raw evidence: [tests](test-results.txt), [CLI smoke](smoke-results.txt), [benchmark/environment](benchmark.json), [audit JSON](dependency-audit.json), [original audit output](dependency-audit-results.txt), [build](build-results.txt), [lint](lint-results.txt), [format](format-results.txt). Journal benchmarks measure exact idempotent replay, not sustained ingestion capacity. The 15,000 ms budget was defined before measurement.

Synthetic annotations and independent calculations verify software invariants and error boundaries. Statement coverage is not branch coverage, security certification, factual truth, causal identification, calibrated forecasting or financial predictive validity. No third-party dataset/API coverage or trading profitability is established. Audits do not exclude unknown vulnerabilities. GitHub Actions repeats locked checks on Python 3.12/3.13; consult Actions for exact commit results.

## Actual sixty-component verification

[Raw local integration](integration-results.txt) and [pinned sibling revisions](integration-versions.json). Reproduce with every sibling synced at its recorded revision:

```sh
uv run python scripts/integration_execution.py --workspace ..
```

The integration runs actual installed CLIs for the new twenty and invokes the prior forty-component verification. It checks simulation risk/margin admission, OMS/matching/book/feed/replay contracts, exact portfolio fees/cash/inventory conservation, reconciliation/exposure/report generation, and actual optimization/Monte Carlo/backtest/attribution/challenge scenarios. Risk settlement atomically replaces the reservation with reported filled exposure inside component 59. Mirroring across separate sibling states uses explicit stable IDs and adapters, not a distributed transaction. Integer tick/USD-cent conversion in the cost adapter is explicit and asserts no lost value. Role proposals are deterministic source baselines with no LLM provider; all numerical/challenge/market examples are synthetic and establish no current venue compliance or empirical profitability. CI pins the other 59 public repositories and repeats the scenario.
