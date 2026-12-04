> Current canonical location: [component folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/audit-and-governance). The root repository is public; earlier repository-placement/privacy statements below describe the historical release.

# Audit and Governance

**Component 76** of the Global Financial Intelligence & Quantitative Trading Platform. Version 0.1.0 is a standalone local audit ledger, decision history, and versioned data-lineage system, accessible through a Python library and JSON command-line interface.

## Implemented

- Strict audit, lineage, decision, and research event schemas.
- Transactional append-only application operations with idempotent event identifiers.
- HMAC-SHA256 record chaining, full-chain verification, and signed checkpoints.
- Queries by sequence, component, kind, actor, resource, and research correlation ID.
- Versioned entity lineage with ancestor reconstruction, content-digest consistency, immutable producers, and cycle rejection.
- Decision status and rationale history, research code revisions, and entity version/hash references.
- Component 75 audit import with contiguous source-sequence validation, source-record digests, and safe duplicate retries.
- Private local files, bounded JSON input, redacted validation failures, reproducible tests, and a real component 75 integration check.

The library has no other component runtime dependency. The importer consumes exported component 75 records; the integration script additionally needs component 75's checkout/environment. This version has no network server, distributed service, hosted dashboard, or public deployment.

## Start locally

Requires Python 3.12+ on a POSIX system and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked
uv run platform-audit init
uv run platform-audit append --file examples/research.json
uv run platform-audit query --kind decision
uv run platform-audit lineage --entity clean-data --version v1
uv run platform-audit checkpoint > trusted-checkpoint.json
uv run platform-audit verify --checkpoint trusted-checkpoint.json
```

`init` creates `.local/audit.db` and `.local/audit.key`, with no default credential, no overwrite, and no automatic replacement key. Set `AUDIT_DATABASE` and `AUDIT_KEY_FILE` to choose private paths. Keep parent directories 0700 and files 0600. Checkpoints are not secret keys, but preserve a trusted checkpoint independently of the mutable ledger. Do not commit real event data or key material.

`append` accepts one event or an array of 1–1000 events. `--file -` reads JSON from stdin, limited to 4 MiB. `query` returns verified record envelopes as JSON, paginated with `--after` and `--limit` (1–1000). Output can be redirected to a controlled export file. `checkpoint` prints a signed JSON checkpoint; `verify` optionally checks that a saved checkpoint's authenticated prefix remains in the ledger. Commands fail with exit code 2 and redacted errors on invalid input, storage errors, or detected integrity failures.

## Import component 75 security events

Export all relevant `/v1/audit` pages through an authorized component 75 client, preserve their source IDs, and pass an array of the unchanged source records:

```sh
uv run platform-audit import-iam --instance local-iam-01 --file iam-audit-export.json
```

Use a stable, unique instance name for each source database, including after a source reset. The first imported ID must be 1; new IDs must continue without gaps. Reimporting identical rows is safe. Different data under a previously imported source ID fails. The importer preserves a digest of the complete source record and maps known outcome labels to this ledger's vocabulary. It does not fetch credentials or automatically read another component's database.

The importer records source-reported attribution, not independently authenticated actor identity or cryptographic proof of source origin. See the [specification](docs/SPECIFICATION.md) for mapping and trust boundaries.

## Verify

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_audit --cov-report=term-missing --cov-fail-under=95
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv run pip-audit --skip-editable
uv build
```

To run the real integration against the sibling component 75:

```sh
uv sync --project ../security-and-access-management --locked
uv run python scripts/integrate_iam.py
```

The integration creates a temporary IAM database and a real loopback server, exports security events over HTTP, imports them through this component's installed CLI, retries the import, verifies the chain/checkpoint, and checks credential exclusion. It terminates the server and removes its temporary data. It never uses your persistent IAM accounts or keys.

Read the [specification](docs/SPECIFICATION.md), [architecture/recovery](docs/ARCHITECTURE.md), [research](docs/RESEARCH.md), [validation report](docs/TEST_REPORT.md), and [security limits](SECURITY.md).

## Owner and license

Owned and maintained by **Dhruv Pratap Singh**.

- [GitHub](https://github.com/iamdpsingh)
- [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30)
- [Portfolio](https://iamdpsingh.vercel.app/)

Licensed under the [MIT License](LICENSE). Third-party dependencies retain their own licenses. The shared planning repository is private; this component's source is public.

## Canonical component folder

Current development lives in [this folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/audit-and-governance) within financial-platform-context. Run this project independently from this directory. Earlier separate-repository links and test reports are historical release evidence; repository visibility is governed by the root publication policy. See the root [registry](../../COMPONENT_REGISTRY.md) and [consolidated checks](../../README.md#development-and-verification).
