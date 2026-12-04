> Current canonical location: [component folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/financial-data-ingestion). The root repository is public; earlier repository-placement/privacy statements below describe the historical release.

# Financial Data Ingestion

**Component 68**, version 0.1.0, of the Global Financial Intelligence & Quantitative Trading Platform.

Content-addressed immutable raw capture; CSV, NDJSON and UTF-8 document adapters; resumable transaction checkpoints; per-row quarantine; exact lexical JSON decimal preservation; stable fact identities; conditional HTTP capture with ETag/Last-Modified; bounded retry/backoff; and credential-free source handling.

## Run an isolated end-to-end example

Requires Python 3.12+ on POSIX and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked
uv run python scripts/smoke.py
uv run financial-data-ingestion --help
```

The smoke test uses the actual installed CLI and temporary synthetic data. It removes its data and terminates any test services; it never uses persistent credentials or production datasets.

## Interfaces and operation

- Python API: `Ingestor(root)`, `ingest(config, bytes, batch_size=100, max_batches=None)`, `records`, `quarantine`, `fetch`.
- CLI: `ingest --config source.json --file data.ndjson` or `--url URL`; `records`; `quarantine`. Batch options can stop a run deliberately and resume it later.
- Set `INGESTION_ROOT`; default `.local/ingestion`. Raw blobs are named by SHA-256 and verified when reused. SQLite commits normalized rows, quarantine diagnostics and the snapshot cursor together.
- Source config requires `name`; format defaults to `ndjson`, with `id_field=id`, `event_field=event_time`, `available_field=available_at`. CSV uses the same named fields. Text requires explicit `event_time` and `available_at`; it records one document fact, not inferred financial facts.
- Structured records need a source ID and timezone-aware event/publication timestamps. Capture time is the actual ingestion clock. No historical availability is inferred from a file modification time.
- CSV cells remain strings; JSON decimal literals become their exact lexical strings rather than binary floats. Integer JSON values remain integers. Original bytes remain available in raw evidence.
- A malformed row is quarantined with a line number, reason code and raw hash; raw values are not echoed in diagnostics. A completed ingestion can contain quarantine: completion of capture is not a dataset quality pass.
- HTTP uses operator-chosen public credential-free URLs, conditional cache headers, three attempts for retryable HTTP/network failures and capped waits. Redirects and query/credential-bearing URLs are not supported in v0.1. Actual tests use only loopback servers.

## Verify

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_ingestion --cov-report=term-missing --cov-fail-under=90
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

Current development lives in [this folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/financial-data-ingestion) within financial-platform-context. Run this project independently from this directory. Earlier separate-repository links and test reports are historical release evidence; repository visibility is governed by the root publication policy. See the root [registry](../../COMPONENT_REGISTRY.md) and [consolidated checks](../../README.md#development-and-verification).
