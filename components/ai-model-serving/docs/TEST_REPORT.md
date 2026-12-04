# Local v0.1 verification — 2026-12-03

Tested source: `26c4a57aa873216e1f9a4b0c000819ed20f41d77`. Subsequent evidence/CI configuration commits do not change implementation code.

- 23 tests passed; statement coverage 95.07% (required minimum 90%). [Raw suite output](test-results.txt).
- Ruff lint and format checks passed.
- [Actual CLI smoke](smoke-results.txt) passed, with temporary synthetic state.
- [Benchmark](benchmark.json): 41.975 ms for 100 artifact-verified, idempotent synthetic model inference requests with persisted receipts; local budget 5000 ms. This is a single-machine regression budget, not a production throughput promise.
- [Dependency audit](dependency-audit.json): no known vulnerabilities reported for the resolved environment at verification time. It is not a guarantee against unknown issues.
- [Build](build-results.txt): wheel and source archive built successfully with MIT metadata and owner attribution.

GitHub Actions runs locked Python 3.12/3.13 lint, coverage, actual CLI smoke, dependency audit and packaging. Consult the repository's Actions page for commit-specific remote results.
