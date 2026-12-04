Latest verification: [all-component hardening retest, 2026-12-04](retests/2026-12-04/REPORT.md). The original release report follows as historical evidence.

# Local v0.1 verification — 2026-12-04

Tested source: `4af020bf62ed87a2dc47781fcd0e0b4243dec688`. Later evidence/CI-only commits do not alter runtime/tests/scripts/dependencies. [Specification](SPECIFICATION.md), [acceptance](ACCEPTANCE.md), [security](../SECURITY.md) and [web guidance](WEB_GUIDANCE.md) define this bounded release.

| Check | Observed result |
| --- | --- |
| Unit/contract/real-HTTP tests | 14 passed |
| Statement coverage | 94.64% (required ≥90%) |
| Locked lint/format | Passed |
| Actual installed CLI smoke | Passed; authorized read state stable, read-time timestamp intentionally changes; redacted rejection |
| Benchmark | 100 local read examples in 44.736 ms / predeclared 15,000 ms budget |
| Python dependency audit | No known vulnerabilities reported at verification time |
| Optional Node QA dependency audit | 0 reported vulnerabilities |
| Source/wheel build | Passed; MIT license expression/file and owner metadata verified |
| Browser | Chromium 159.0.8154.6; 1440×1000 desktop and 390×844 mobile |
| Accessibility/keyboard | 0 axe WCAG findings/incomplete results at both sizes; skip link, disclosure and region scrolling passed |
| Layout/CSP | No viewport overflow/script errors; separate enforced-CSP rendering passed |

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_command --cov-report=term-missing --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv run pip-audit --skip-editable --format json
uv build
npm ci
npx playwright install chromium
uv run python scripts/browser_qa.py
```

Raw [tests](test-results.txt), [smoke](smoke-results.txt), [benchmark/environment](benchmark.json), [Python audit](dependency-audit.json), [audit output](dependency-audit-results.txt), [Node audit](npm-audit.json), [build](build-results.txt), [lint](lint-results.txt), [format](format-results.txt), [browser results](browser-results.json) and [browser raw output](browser-qa-results.txt). [Desktop](images/desktop.png) / [mobile](images/mobile.png) screenshots were visually reviewed. These use clearly labeled original synthetic UI fixtures. Axe injection alone uses CSP bypass; a separate context tests the actual enforced CSP. Automated/keyboard checks are not disabled-user/screen-reader certification.

## Actual seventy-eight-component integration

[Raw local result](integration-results.txt) · [77 pinned public sibling revisions](integration-versions.json).

```sh
uv run python scripts/integration_platform.py --workspace ..
```

This invokes the prior 63-component workflow, then actual installed 33→34→35→36→67/38→39/65 research contracts, 40 fenced handoffs, 59 risk reservations, 45 simulation schedule, 48 broker latency/partial fills, 44 OMS, 51 portfolio, 50 reconciliation, 37 independent causal/fee/ledger oracle, and 46 validated safe-strategy outbox/kill with a second isolated broker/risk account. Broker and portfolio cash agree at 779.78 with two shares after 0.22 fees. Risk reservations settle partial/full exposure atomically within 59. The supplied synthetic holdout is preregistered before its declared availability and evaluated after maturity; hash tampering is rejected. Premature rejection uses a separate far-future registered plan so cold CLI import speed cannot turn that negative check into a matured evaluation. This tests integrity/timing mechanics, not operator blindness or economic alpha.

60 seeded interacting markets conserve cash plus fee pool and inventory. 78 imports a result observation for every original ID, authenticates against a real ephemeral 75 server, filters reader/admin views to 1/78 snapshots, marks stale/unavailable data, rejects a revoked session, fails closed after IAM shutdown and exports token-free access events to real 76, whose signed checkpoint verifies. No sibling is replaced by a mock in this workflow. Separate unit tests explicitly use a small IAM fault fixture to test redirect/failure branches; integration uses the real component.

CI repeats Python 3.12/3.13 checks, a locked Node/browser/accessibility job and the full workflow with 77 pinned public revisions. Successful exact-HEAD CI is recorded separately in the private registry upon completion.

## Limits

These are documented local scopes with supplied snapshots/identities/evidence assertions and synthetic models, not full master-feature or production completion. No live data/control plane, live trading, arbitrary strategy code execution, external holdout-blindness attestation, calibrated market stylized facts, empirical profitability or remote hosted deployment is claimed. Core approvals are host-trusted adapter assertions; cross-repo effects are cooperating stable-ID retries, not global transactions/exactly-once. Browser HTTP is loopback only; TLS/remote auth/session UX and full feature screens for all 78 components are deferred. Audits do not exclude unknown vulnerabilities, and statement coverage is not branch coverage or security certification.
