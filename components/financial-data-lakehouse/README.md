> Current canonical location: [component folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/financial-data-lakehouse). The root repository is public; earlier repository-placement/privacy statements below describe the historical release.

# Financial Data Lakehouse

**Component 70**, version 0.1.0, of the Global Financial Intelligence & Quantitative Trading Platform.

Native ZSTD Parquet objects, source/date partitions, transactional snapshot manifests, immutable version time travel, content-integrity checks, stable-fact deduplication, additive top-level payload schemas, compaction retaining old snapshots, and non-destructive orphan discovery.

## Run an isolated end-to-end example

Requires Python 3.12+ on POSIX and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked
uv run python scripts/smoke.py
uv run financial-data-lakehouse --help
```

The smoke test uses the actual installed CLI and temporary synthetic data. It removes its data and terminates any test services; it never uses persistent credentials or production datasets.

## Interfaces and operation

- Python API: `Lakehouse(root)`, `commit(dataset, records)`, `query(dataset, version=None, source=None, limit=1000)`, `snapshots`, `compact`, `orphans`.
- CLI: `append --dataset facts --file records.json`, `query --version 1`, `snapshots`, `compact`, `orphans`.
- Set `LAKEHOUSE_ROOT`; default `.local/lakehouse`. SQLite commits catalog versions atomically after immutable data objects have been written. An interrupted unpublished write may leave an orphan object; readers use committed manifests only.
- Parquet has native timestamp/identity columns, a JSON payload and the validated original envelope. Money remains exact lexical strings in JSON; this is not an inferred decimal analytics schema. DuckDB reads/writes the real Parquet files with bounded internal queries and no caller-supplied SQL.
- Objects are grouped by source/UTC event date and addressed by their byte digest. Each snapshot records file hashes, row counts, payload field kinds and operation. Reads verify file and manifest integrity first.
- New top-level payload keys are additive/optional. Incompatible kind changes fail; deeper semantic schema remains the responsibility of component 71. Repeated facts preserve the first accepted envelope.
- Compaction creates a new manifest and replacement objects without deleting files referenced by older snapshots. Historical reads remain valid. `orphans` lists unreferenced files and never deletes them.
- Initial scope caps a dataset and each query/compaction at 10,000 facts. DuckDB uses two threads and a 256 MiB memory setting. This is intended for bounded local validation, not institutional data volumes.

## Verify

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_lakehouse --cov-report=term-missing --cov-fail-under=90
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

Current development lives in [this folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/financial-data-lakehouse) within financial-platform-context. Run this project independently from this directory. Earlier separate-repository links and test reports are historical release evidence; repository visibility is governed by the root publication policy. See the root [registry](../../COMPONENT_REGISTRY.md) and [consolidated checks](../../README.md#development-and-verification).
