# Component 76 validation report

Date: 2026-12-03 (Asia/Kolkata). Local source revision: `3badd82f3c11945fb6a76910345b1462d19249e7`. Scope: standalone local version 0.1.0; no hosted service or production deployment.

## Automated tests

Command: `uv run pytest -q --cov=platform_audit --cov-report=term-missing --cov-fail-under=95`

Result: **78 passed**, no warnings, **99.21% statement coverage**; the predeclared 95% minimum passed. [Raw output](test-results.txt).

Tests cover atomic batches and rollback, identical/conflicting retries, private files and startup keys, restart persistence, four concurrent writers, metadata/content/identifier/time/link tampering, missing/reordered records, checkpoint authentication, and anchored suffix deletion. Schema and lineage tests cover versioned ancestor reconstruction, external roots, conflicting hashes, duplicate producers, and cycles. CLI tests cover each command, stdin, bounded files, nonzero integrity failures, and sensitive-input redaction.

The unanchored-truncation test explicitly confirms that removing a valid suffix is not detectable without a retained checkpoint. Coverage is not a security proof or formal protocol audit.

## Real CLI verification

Command: `uv run python scripts/smoke.py`

[Passed](smoke-results.txt): actual installed CLI initialization, append, duplicate retry, decision query, lineage, signed checkpoint verification, and nonzero failure after deleting an anchored tail record. Only temporary synthetic data was used.

## Real component 75 → 76 integration

Command: `uv run python scripts/integrate_iam.py`

Component 75 checkout: `17b990fcdcd3f5d082af9fc5d88586dfb6857530` (application source unchanged from the requested retest).

[Passed](iam-integration-results.txt): started the actual component 75 executable on loopback with a temporary database and synthetic credentials; fetched its HTTP audit stream after bootstrap/login/secret-write; imported three records through component 76's installed CLI; retried with no duplicates; checked exact actor mapping, chain/checkpoint verification, and exclusion of the synthetic password/token/secret value. The server was stopped and temporary data removed.

This confirms current implementation interoperability. It is not source-event signing, multi-user authorization in component 76, continuous audit delivery, or a deployed integration.

## Static, dependency, and packaging checks

- `uv sync --locked`: passed; versions are pinned in uv.lock.
- `uv run ruff check .`: [passed](lint-results.txt).
- `uv run ruff format --check .`: [passed](format-results.txt).
- `uv run pip-audit --skip-editable --format=json`: no known third-party vulnerabilities reported; the editable local application is excluded ([result](dependency-audit.json)).
- `uv build`: wheel and source distribution [built](build-results.txt).

The GitHub workflow is configured for Linux/Python 3.12 and 3.13, including the real integration with pinned component 75 source. This local report does not claim a remote CI outcome before that workflow runs.

## Local performance

Command: `uv run python scripts/benchmark.py`

Environment: Python 3.12.12, Darwin, arm64. One temporary local SQLite ledger; 1000 synthetic audit events; actual HMAC-SHA256; one atomic batch and 20 complete verifications. No network overhead or large lineage graph is included.

- Batch append: **30.396 ms**, under the predeclared 5000 ms budget.
- Full verification median: **27.467 ms**.
- Full verification p95: **30.557 ms**, under the predeclared 1000 ms budget.

[Raw workload, environment, and measurements](benchmark.json). These are small local regression measurements, not production SLOs, scale benchmarks, or capacity guarantees.

## Completion limits

Version 0.1 acceptance is defined in [SPECIFICATION.md](SPECIFICATION.md). [SECURITY.md](../SECURITY.md) and [ARCHITECTURE.md](ARCHITECTURE.md) define the trusted writer/key/host boundary, plaintext event storage, independent checkpoint-retention requirement, missing source-origin authentication, and scaling limits. Managed keys, WORM storage, off-host anchoring, remote auth, retention/migrations, production recovery automation, and regulatory certification remain outside this release.
