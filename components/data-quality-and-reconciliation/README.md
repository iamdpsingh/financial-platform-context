> Current canonical location: [component folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/data-quality-and-reconciliation). The root repository is public; earlier repository-placement/privacy statements below describe the historical release.

# Data Quality and Reconciliation

**Component 71**, version 0.1.0, of the Global Financial Intelligence & Quantitative Trading Platform.

Strict captured-fact envelope/hash validation; configurable column types, required values, bounds, enums and safe simple patterns; business-key uniqueness; reference membership; event freshness/publication checks; explicit nonempty dataset gates; reason-only quarantine; and exact grouped decimal reconciliation.

## Run an isolated end-to-end example

Requires Python 3.12+ on POSIX and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked
uv run python scripts/smoke.py
uv run data-quality-and-reconciliation --help
```

The smoke test uses the actual installed CLI and temporary synthetic data. It removes its data and terminates any test services; it never uses persistent credentials or production datasets.

## Interfaces and operation

- Python API: `validate(records, rules, as_of=...)`, `reconcile(records, amount=..., group_by=[...], expected=[...])`.
- CLI: `validate --records records.json --rules rules.json --as-of UTC_TIME`; `reconcile --records records.json --rules totals.json`.
- Rules contain `columns` mapping names to `type` (`string`, `decimal`, `integer`, `boolean`, `timestamp`), `nullable`, optional `minimum`, `maximum`, `allowed`, and `pattern`. Simple patterns are restricted to one character class/quantifier and bounded input length; arbitrary executable or nested expressions are not accepted.
- Dataset options: `allow_extra`, `minimum_rows` (default 1), `unique_by`, `foreign_keys`, `max_age_seconds`, and `publication_after_event`. Freshness compares event time with explicit `as_of`; forecasts may explicitly disable the observed-fact publication ordering rule.
- All duplicate business-key rows are rejected, rather than silently choosing one. Quarantine contains row index, verified record ID where available and reason codes, not raw rejected payloads.
- The report separates row acceptance from the overall `passed` gate. Consumers must require a successful gate before publication. Empty input fails unless explicitly permitted.
- Reconciliation requires an explicit grain. If a `currency` field exists it must be in `group_by`. Missing, extra, duplicated or mismatched expected groups fail. Decimal strings/integers are exact; binary floats, nonfinite values, more than 38 significant digits or scales outside 18 places are rejected. Totals use an 80-digit local arithmetic context.
- Exit 0 means pass, 1 means a completed check with quality/reconciliation failures, and 2 means invalid input/configuration. Reports are JSON and can be saved as evidence.

## Verify

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_quality --cov-report=term-missing --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv run pip-audit --skip-editable
uv build
```

[Specification and decisions](docs/SPECIFICATION.md), [validation evidence](docs/TEST_REPORT.md), and [security/operational boundaries](SECURITY.md) describe the acceptance scope. CI checks Linux/Python 3.12 and 3.13. Local verification is on macOS/Python 3.12. No production deployment is included.

## Owner and license

Owned and maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/).

[MIT License](LICENSE); third-party dependencies and datasets retain their own rights. This component repository is public; the central planning/context repository is private.

## Canonical component folder

Current development lives in [this folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/data-quality-and-reconciliation) within financial-platform-context. Run this project independently from this directory. Earlier separate-repository links and test reports are historical release evidence; repository visibility is governed by the root publication policy. See the root [registry](../../COMPONENT_REGISTRY.md) and [consolidated checks](../../README.md#development-and-verification).
