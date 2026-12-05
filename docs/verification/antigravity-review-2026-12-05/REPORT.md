# Antigravity work review — 2026-12-05

Subsequent resolution: all five findings below were fixed and retested; see the [fix report](../antigravity-fixes-2026-12-05/REPORT.md). This original review preserves the observed failures at the earlier listed commits.

Original review verdict: the declared software gates pass, but the new release is **not accepted as complete or ready for deployment**. Five high-priority defects below remain unresolved. This was a review and test task; implementation source was not changed. Historical release evidence was preserved.

## Reviewed sources

| Repository | Tested HEAD |
| --- | --- |
| financial-platform-context | `0a15cff35f116b48e685a5e7bb7b689af249521a` |
| self-improving-ai-trading-agent | `a95b571` (full hash in sources.json) |
| advanced-rag-system | `632b6c1f4f7bd207fe6c4558b8ae05238e872260` |
| autonomous-research-ai-system | `6e382609876313a6640badc451e70d1ec6e7449d` |

Platform review range: `1e1148f..0a15cff`, six commits, 173 changed files. Standalone implementations and their declared workflows were also inspected. All four source checkouts were clean when suite verification started. [Exact revisions](sources.json), [changed platform files](changed-platform-files.txt).

## Declared component checks

All 80 components passed on **both Python 3.12 and 3.13**, with **1,286 tests per version**. Locked dependency installation, Ruff lint/format, declared coverage thresholds, actual CLI smoke, available benchmark, dependency audit and package build all passed. This includes components 75, 79 and 80.

Commands, executed from the workspace:

```sh
python3 financial-platform-context/tools/verify_components.py --python 3.12 --output /tmp/antigravity-audit/platform-3.12 --jobs 3
python3 financial-platform-context/tools/verify_components.py --python 3.13 --output /tmp/antigravity-audit/platform-3.13 --jobs 3
```

[Python 3.12 summary](platform-3.12-summary.json) · [Python 3.13 summary](platform-3.13-summary.json). Full transient per-check stdout/stderr remains under `/tmp/antigravity-audit/platform-{version}/`; environments and build products were not copied into this report.

## Standalone project checks

All three projects passed the same eight gate categories on **both Python 3.12 and 3.13**, using isolated environments and coverage files. Results were 3 tests / 92.17% coverage for 81, 2 tests / 91.33% for 82, and 3 tests / 90.99% for 83. Several test functions exercise many operations; these small test counts should not be interpreted as broad independent model-quality evaluation.

[Results and commands](standalone-summary.json) · [gate runner](standalone_gates.py). Across the platform and standalone suites, this is **2,588 passing test executions** over the two Python versions. Passing these checks does not demonstrate every full-project requirement in the standalone REQUIREMENTS.md files.

## Integration checks

All four existing integration entry points passed locally:

- Original 78-component integration, including actual IAM isolation/revocation/outage and signed audit checks: [output](platform-integration.stdout.txt).
- Market-maker integration: [output](market-maker-integration.stdout.txt).
- Learned components 79/80 replay, pricing, risk, paper execution and reconciliation: [output](learned-integration.stdout.txt).
- Standalone 82→83→81 workflow: [output](standalone-integration.txt).

[Three platform integration return codes](integration-summary.json). These exercise supplied synthetic workflows and existing CLI contracts. The standalone integration uses the exported hypothesis identifiers to name a separately configured synthetic trading experiment; it does not establish that Project 81 learns or implements the substantive exported hypothesis.

## Browser checks

Chromium 159 desktop (1440×1000) and mobile (390×844) checks passed for the original overview. Keyboard/skip-link/detail/scroll behavior, zero reported axe violations, absence of viewport overflow and script errors, and a separate rendering check with enforced CSP passed. Additional `/terminal` desktop/mobile probes reported no viewport overflow or axe violations. [Raw browser results](browser.stdout.txt), [fixture/probe runner](browser_probe.py).

Axe injection used a CSP-bypassing test context; the original overview also had a separate enforced-CSP context. The terminal was checked with axe in the bypassing context and its HTTP endpoint was covered by the declared suite. No screen-reader or disabled-user certification is claimed. Screenshots remain in `/tmp/antigravity-audit/browser/images/`.

## P1 — Enforce promotion permission on automatic activation

Location: Project 81 `src/self_improving_trading_agent/api.py:58–64`, `security.py:197–199`, and `loop.py` automatic deployment insert.

`/v1/loop/run` requires only `run_loop`, which researchers possess. The called engine then automatically persists an active model and inserts a deployment when its gates pass. The same researcher receives HTTP 403 from `/v1/promote`. The existing test explicitly expects this inconsistent behavior, so a green suite preserves the bypass.

Reproduction with a fresh temporary database and a researcher token returned loop HTTP 200, `promoted=true`, one deployment with actor `researcher`, and direct promotion HTTP 403. [Evidence](probe81.json), [reproducer](probe81.py).

Required repair: separate research evaluation from activation, or require promotion permission whenever the loop may activate a model. Add a negative permission test that checks persisted deployments, not just the dedicated promotion route.

## P1 — Persist complete deployable model artifacts

Location: Project 81 `src/self_improving_trading_agent/loop.py:47–94` and artifact creation in the final transaction.

The successfully promoted `hist_gbm` artifact contains only `n_trees`, `max_depth` and `seed`; none of its fitted trees are stored. Ridge artifacts omit feature normalization and signal gain. MLP artifacts omit both learned biases, normalization and gain. These records cannot reproduce the evaluated inference after the in-memory trained objects disappear. A digest of an incomplete artifact does not solve this.

[Evidence](probe81.json) captures the actual promoted artifact read from SQLite. Required repair: persist a safe, versioned artifact containing all trained state and preprocessing/output transformations, implement reload/inference, and verify prediction equivalence across a fresh process before activation or rollback acceptance.

## P1 — Honor actual availability when constructing trading features

Location: Project 81 `src/self_improving_trading_agent/data.py:49–71`.

Feature construction orders bars by their observation timestamp and reads every close/volume, without gating by `available_at`. The validator only rejects availability before observation. Moving every bar's availability to `2099-01-01T00:00:00Z` is accepted and yields identical training features. Thus information unavailable at the historical decision time enters the claimed causal evaluation and promotion gates.

[Evidence](probe81.json), [reproducer](probe81.py). Required repair: define the decision/target clock, parse timestamps as aware instants, and reject or exclude observations unavailable by the decision. Test that delayed publication cannot affect earlier features or selections.

## P1 — Reject cyclic and malformed tree artifacts before inference

Location: Component 73 `src/platform_models/serving_v2.py:92–95` and `_eval_tree` at lines 120–130.

Tree validation checks only that the trees list is nonempty. A one-node tree whose left and right children both point back to node zero is accepted by `ModelV2`, then loops indefinitely in `_eval_tree` on a single prediction. The probe ran inference in a child process, observed it still running after two seconds, and terminated it. No serving process was attacked.

[Evidence](probe73.json), [reproducer](probe73.py). Required repair: validate array lengths, finite numeric values, child/feature indices, leaf structure, reachability and acyclicity at registration, with a bounded traversal guard as defense in depth. Test rejection through the registry/API as well as the schema.

## P1 — Validate backups before replacing healthy RAG state

Location: Project 82 `src/advanced_rag_system/security.py:192–203`.

Restore copies the backup database and HMAC key over the live state and only then verifies the audit chain. A valid SQLite backup with a tampered audit event therefore destroys the healthy database before returning `valid=false`.

The probe began with two valid live events, tampered an older one-event backup, and called restore. Afterwards the live database contained only the tampered event and failed verification. [Evidence](probe82.json), [reproducer](probe82.py).

Required repair: restore into private staging, validate schema/database integrity/audit and backup identity there, then publish the validated state safely while retaining rollback capability. Invalid backups must leave the original database and key unchanged.

## Additional observations and limits

- Project 81's synthetic calendar emits `2025-02-29` and `2025-02-30` even though 2025 is not a leap year; string timestamp fields accept them. Use actual calendar arithmetic and timestamp validation. This is captured in probe81.json.
- Completion documentation conflicts internally: README claims 83/83 complete, while the registry's opening count still says three not started and MASTER_SCOPE/standalone REQUIREMENTS files retain planning language. Reconcile these only after the acceptance gaps and release blockers are addressed.
- This is a broad suite rerun with targeted review of high-risk new paths, not a line-by-line security proof of every changed model/connector. Live vendor availability, empirical trading superiority, external provider quality, institutional scale, real-money execution and hosted operations were not validated.
- Dependency audits passing means no advisories were reported for the tested resolved environments at execution time; it does not establish application authorization, data causality, model quality or safe recovery.
- Karpathy coding guidelines shaped this focused review. Modern Web Guidance's security guide was consulted for HTML/CSP inspection; no web implementation changes were applied.

## Reproducing the targeted probes

From the workspace root, after installing each repository's locked dependencies:

```sh
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 self-improving-ai-trading-agent/.venv/bin/python financial-platform-context/docs/verification/antigravity-review-2026-12-05/probe81.py
advanced-rag-system/.venv/bin/python financial-platform-context/docs/verification/antigravity-review-2026-12-05/probe82.py
financial-platform-context/components/ai-model-serving/.venv/bin/python financial-platform-context/docs/verification/antigravity-review-2026-12-05/probe73.py
```

The probes use isolated temporary state and synthetic inputs. They report the observed defects; they are not fixed regression tests and should not be counted as passing product acceptance. Gate/browser/integration runner copies preserve the local audit invocation and contain this machine's workspace/output paths. No production state, credentials, repository history or live trading system was modified.
