# Antigravity defect fixes — 2026-12-05

All five findings from the [original review](../antigravity-review-2026-12-05/REPORT.md) are fixed for the supported local contracts. The original failing evidence remains historical. There are **59 added regression cases**, and **2,706 passing test executions** across Python 3.12 and 3.13 after the fixes.

## GitHub CI verification

All ten jobs passed on the pushed revisions: both Python matrices in all four repositories, plus the consolidated Linux integration and browser/accessibility jobs. [Recorded job/step results](ci-results.json).

- [Consolidated platform — `60c3ae9`](https://github.com/iamdpsingh/financial-platform-context/actions/runs/47474110755).
- [Trading agent — `763b869`](https://github.com/iamdpsingh/self-improving-ai-trading-agent/actions/runs/47474110344).
- [RAG — `313855e`](https://github.com/iamdpsingh/advanced-rag-system/actions/runs/47474109834).
- [Research — `d76d5a1`](https://github.com/iamdpsingh/autonomous-research-ai-system/actions/runs/47474109940).

The difference between the implementation commits below and these CI revisions is documentation/evidence only. This CI annotation also changes no executable source.

## Fixed behavior

| Finding | Correction and regression evidence |
| --- | --- |
| 81: promotion permission bypass | The server supplies activation authority from authenticated permissions. Researchers can persist statistically accepted `validated` candidates but cannot create deployments. Only promotion-authorized users activate candidates. Tests check persisted deployments, forged config/actor input and subsequent authorized promotion. |
| 81: incomplete predictors | Versioned data-only artifacts persist normalization/gain and full Ridge, fitted GBM and MLP state, including biases. Reloaded predictions must match evaluation before persistence. Tests compare all three families against fitted-model predictions in fresh processes; the SDK supports checksum-verified inference without retraining. |
| 81: future-available observations | Timestamp parsing enforces real calendar dates and aware instants, normalized to fixed-precision UTC. The close-decision contract rejects bars published after the close, including fractional delays, before fitting. Synthetic generation uses actual calendar arithmetic. |
| 73: cyclic trees hang inference | Registration and reload validate numeric arrays, indices, leaves, reachability and acyclicity. Traversal has an additional node-count bound. Tests reject malformed/cyclic/shared-child trees without persisting them and exercise the independent traversal guard. |
| 82: invalid restore destroys live state | A private staged snapshot must pass database, schema/version, foreign-key and audit verification before a transactional SQLite restore. The live audit key is retained. Corruption, wrong keys, invalid schemas, missing/symlink backups and interrupted publication preserve live database bytes and key. The same defect was also found and corrected in 81 and 83, with the same regression cases. |

## Exact tested sources

| Repository | Tested commit | Tests per Python version | Coverage |
| --- | --- | ---: | ---: |
| financial-platform-context, all 80 folders | `2cb050f` | 1,300 | Every declared component gate passed |
| Component 73 within the platform | `2cb050f` | 39 (included above) | 92.40% |
| self-improving-ai-trading-agent | `6901263` | 30 | 93.64% |
| advanced-rag-system | `a1f979d` | 11 | 91.70% |
| autonomous-research-ai-system | `00211f9` | 12 | 91.18% |

[Full commit identities](sources.json). All four checkouts were clean when the final locked matrices started. Documentation/evidence updates follow these tested implementation commits without changing executable code.

## Component matrix checks

All 80 folders passed locked dependency installation, lint/format, declared tests/coverage, actual CLI smoke, available benchmark, dependency audit and package build on Python 3.12 and 3.13. This reruns 75, 79 and 80 as well as the changed 73.

[Python 3.12 summary](platform-3.12-summary.json) · [Python 3.13 summary](platform-3.13-summary.json). Per-check raw logs for the affected component are under `ai-model-serving/<version>/`; complete transient logs and isolated environments remain under `/tmp/antigravity-fixes/platform-<version>/`.

## Standalone project checks

The same eight gate categories passed for all three standalone projects on both Python versions. [Commands, revisions and return codes](standalone-summary.json). Relevant raw checks are preserved under each project name and Python version in this report folder. No dependency or lockfile changes were needed.

## Integration checks

All four actual installed CLI workflows passed after the fixes:

- [Original 78-component platform workflow](platform-integration.stdout.txt), including actual IAM isolation, revocation, outage handling, signed audit, strategy, paper/risk and reconciliation paths.
- [Market-maker to risk/paper/reconciliation](market-maker-integration.stdout.txt).
- [Learned replay/hedging integrations for 79/80](learned-integration.stdout.txt).
- [Standalone 82→83→81 workflow](standalone-integration.txt).

[Final platform integration return codes](integration-summary.json). An initial attempt lacked component-local environments; `tools/prepare_integrations.py --python 3.12` rebuilt them from locked dependencies. A concurrent audit attempt then exceeded the external runner's 240-second deadline for the full-platform workflow; that [attempt is retained](integration-initial-attempt.json). The unchanged full-platform command passed when rerun alone using its existing internal time limits. No failing assertions were suppressed or product thresholds relaxed.

## Compatibility and remaining scope

- Older incomplete Project 81 predictor records cannot be reconstructed from their saved training settings. Inference, promotion and rollback reject them; retrain with fresh evaluation data. Historical records are retained.
- Restore now requires the existing workspace's audit-key identity. A different key is rejected before publication. New-host recovery requires securely provisioning the original private key before opening the workspace; restore never performs an unsafe two-file DB/key swap.
- Late-published market observations must be aligned upstream to a valid later decision time. This release's feature contract decides at each close and rejects unavailable observations rather than silently using them.
- These fixes close the reported defects, not every broader standalone full-project requirement. The central status distinguishes implemented software and passing gates from pending full-project acceptance. Empirical profitability, general research quality, arbitrary provider behavior, live trading and hosted scale were not established by these tests.
- No UI implementation changed in this fix batch. The prior review's browser evidence remains historical; the complete component suite and actual CLI integrations were rerun here.
