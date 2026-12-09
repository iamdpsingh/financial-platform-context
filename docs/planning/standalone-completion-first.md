# Standalone projects first — 81–95

User direction confirmed2026-12-09: complete **all15 standalone projects81–95**, including proper independent documentation, before moving to ArthaVenture. ArthaVenture remains on hold. Preserve each project's repo, ownership, model/data/private state and optional reusable contracts. Do not treat the central repository as a sixteenth standalone product.

## Operating scope and completion

The user requires **free-only local releases**. Use free public sources or explicitly entitled free provider tiers, with applicable rights, coverage and account/key requirements recorded. Do not require a paid data subscription, hosted service or billable model. Do not silently fall back to premium feeds, create accounts, grant entitlements or claim that free API access implies unrestricted redistribution. Keep deterministic/local reasoning paths functional. Live financial actions and public production deployment remain outside this task.

All full acceptance gates remain open until supported by source-specific evidence: actual domain functionality and independently reconciled finance, free-source capture/rights/time/coverage, frozen quality and adversarial/failure evaluation, usable documented interfaces, recoverable state, security and measured local operation. Unit counts, initial CLI packages and a v1 version number alone do not establish closure. Do not reduce original full requirements to make a checkbox pass; record source limitations and unresolved requirements explicitly. See [free data choices](FREE_DATA_POLICY.md) and the [machine completion record](../../standalone-completion.json).

## Current source inventory and next work

| ID | Independent project | Observed base source | Full acceptance | Concrete next work |
| --- | --- | --- | --- | --- |
| 81 | [Self-Improving AI Trading Agent](https://github.com/iamdpsingh/self-improving-ai-trading-agent) | `5730c2621a6e` | OPEN | Integrate canonical exact fills into a versioned paper mode; reconcile latency, fees, cash/inventory, corporate actions and restart without rewriting legacy sessions. |
| 82 | [Advanced RAG System](https://github.com/iamdpsingh/advanced-rag-system) | `313855e5a104` | OPEN | Qualify free-source ingestion/capture, retention/revocation and frozen annotated evidence-quality/operational benchmarks after the empty-ACL/temporal corrections. |
| 83 | [Autonomous Research AI System](https://github.com/iamdpsingh/autonomous-research-ai-system) | `77a0414d715f` | OPEN | Qualify v1 domain tools, verifier/sandbox trust boundaries and zero-external-cost operation with independent negative/failure/recovery benchmarks. |
| 84 | [10-K Risk-Language Detector](https://github.com/iamdpsingh/10k-risk-language-detector) | `345002a4ff5d` | OPEN | Qualify SEC raw capture, filing selection, section extraction/alignment and a cited issuer/year review workflow on reviewed layouts. |
| 85 | [Insider-Trade Watcher](https://github.com/iamdpsingh/insider-trade-watcher) | `dca5aeca877b` | OPEN | Implement safe Form4 XML normalization, owner/footnote handling and explicit amendment mapping before source-qualified cluster monitoring. |
| 86 | [Options Flow Scanner](https://github.com/iamdpsingh/options-flow-scanner) | `7fb2900c3df4` | OPEN | Qualify a zero-cost chain snapshot adapter, actual volume/OI coverage and unavailable behavior; retain indicative-feed limits and never infer aggressor intent. |
| 87 | [Crash Replay Stress-Tester](https://github.com/iamdpsingh/crash-replay-stress-tester) | `911652944382` | OPEN | Qualify free historical coverage and explicit corporate-action/benchmark/cost conventions; independently reconcile portfolio replay and recoverability. |
| 88 | [Earnings-Call Tone Tracker](https://github.com/iamdpsingh/earnings-call-tone-tracker) | `488c23788a2f` | OPEN | Execute an identified free sentiment model on rights-cleared transcripts with speaker/section attribution and a frozen annotated evaluation. |
| 89 | [Sector Correlation Heatmap](https://github.com/iamdpsingh/sector-correlation-heatmap) | `94ffa2a30864` | OPEN | Qualify free price panels, sector/proxy definitions, missingness and accessible heatmap/report workflows with independent covariance references. |
| 90 | [Dividend Cashflow Forecaster](https://github.com/iamdpsingh/dividend-cashflow-forecaster) | `d6cafd2df504` | OPEN | Qualify free declared dividend/corporate-action capture, record/payment conventions and independently reconciled forecast/actual cash flows. |
| 91 | [Order-Book Visualizer](https://github.com/iamdpsingh/order-book-visualizer) | `e297dc602e44` | OPEN | Qualify free venue L2 capture and explicit snapshot/update/checksum/sequence semantics; preserve recovery/coverage and usable source drilldown. |
| 92 | [Backtesting Engine from Scratch](https://github.com/iamdpsingh/backtesting-engine-from-scratch) | `1f75b19c73f7` | OPEN | Implement durable mid-tape checkpoint/restart plus independent cash/position/fee/action/FX reconciliation and source/calendar/universe coverage. |
| 93 | [Option Pricer](https://github.com/iamdpsingh/option-pricer) | `c4870a86c483` | OPEN | Implement and evaluate calibrated surfaces/convergence and supported settlement/payoff coverage using free or operator-supplied snapshots. |
| 94 | [Robust Strategy](https://github.com/iamdpsingh/robust-strategy) | `d6802b93addf` | OPEN | Expand frozen walk-forward/regime/perturbation evaluation, complete trial provenance and independent promotion/rollback lifecycle gates. |
| 95 | [Risk Model](https://github.com/iamdpsingh/risk-model) | `b2c2ceec08a6` | OPEN | Implement independent risk calibration/coverage backtests, nonlinear/factor/liquidity scope and exact position/valuation reconciliation. |

The source inventory is read from the actual checkouts on 2026-12-09, not inferred from old central pins. Projects 82 and 83 have advanced beyond earlier registry references. New 81/82 increments are tracked by their exact changed-file hashes and test evidence until committed. Historical source pins/evidence retain their original meaning; uncommitted work is never represented as a published release.

## First verification increments

Project 81's v0.4 adds a separate exact execution-ledger audit through SDK/CLI/guarded API: exact cash/fees, rational FIFO basis, signed fills, record-time dividend entitlement, splits and explicit mark/FX valuation. It does not invent actual fills from existing weight traces or automatically rewrite old paper sessions. The canonical-fill paper migration remains required.

Project 82's v0.3 fixes explicit empty entitlements becoming wildcard access. Upper SYSTEM_KNOWN as_of filtering precedes model fitting and cache lookup; historical versions remain subject to current deletion/revocation. Local ingestion time is preserved separately from publication. Existing as_of_cutoff retains its older freshness-warning meaning. Caches bind principal, permissions, temporal snapshot and cutoff. Redaction, HTTP size limits and evidence hash validation accompany the correction.

Fresh software baselines for 82/83 are recorded separately from full acceptance. Source 83's newer v1 must still meet independent domain/security/operational qualification; it is not automatically marked complete by its version label.

## Sequence and handoff

Work through the project-owned gaps while maintaining this inventory and each repo's requirements, contracts, examples, test/evaluation evidence, setup/operation/recovery notes, supported/deferred behavior and one concrete next task. Keep financial/scientific uncertainty visible. Update the main registry/roadmap only with exact verified source/evidence, and preserve IDs 01–95. ArthaVenture development resumes only after all 15 standalone projects close their documented full-project gates.

## Pull requests for 9 December 2026

The table records the revisions tested locally. These reviews leave the release criteria above open. Each wheel was built and installed in isolation and its CLI help ran successfully. Projects 81–83 also passed the same test counts under Python 3.13. The shared decimal fix in 84–95 rejects out-of-range values before rounding and isolates calculations from caller settings.

| ID | Review | Tested revision | Python 3.12 tests passed |
|---|---|---|---:|
| 81 | [Self-Improving AI Trading Agent](https://github.com/iamdpsingh/self-improving-ai-trading-agent/pull/2) | [`477506812a`](https://github.com/iamdpsingh/self-improving-ai-trading-agent/commit/477506812a31d592d64a885c2a22761acc3975ec) | 123 |
| 82 | [Advanced RAG System](https://github.com/iamdpsingh/advanced-rag-system/pull/1) | [`f130da503c`](https://github.com/iamdpsingh/advanced-rag-system/commit/f130da503c72f77de133f37b6ad8a45a8c1aff20) | 33 |
| 83 | [Autonomous Research AI System](https://github.com/iamdpsingh/autonomous-research-ai-system/pull/1) | [`a7e3bbd319`](https://github.com/iamdpsingh/autonomous-research-ai-system/commit/a7e3bbd31990b86dbfa89e5ed7790ac36a403d1c) | 29 |
| 84 | [10-K Risk-Language Detector](https://github.com/iamdpsingh/10k-risk-language-detector/pull/2) | [`b932a9145e`](https://github.com/iamdpsingh/10k-risk-language-detector/commit/b932a9145e06629f0e24f0202e59fb438bf9e2d7) | 64 |
| 85 | [Insider-Trade Watcher](https://github.com/iamdpsingh/insider-trade-watcher/pull/2) | [`51a2eb92a2`](https://github.com/iamdpsingh/insider-trade-watcher/commit/51a2eb92a2d97b21e0c9081caadbbf0fb81aa0a5) | 67 |
| 86 | [Options Flow Scanner](https://github.com/iamdpsingh/options-flow-scanner/pull/2) | [`8a92ae2eaa`](https://github.com/iamdpsingh/options-flow-scanner/commit/8a92ae2eaa079b26c76d4031b42b5c98e275ba45) | 67 |
| 87 | [Crash Replay Stress-Tester](https://github.com/iamdpsingh/crash-replay-stress-tester/pull/2) | [`3dc6d15504`](https://github.com/iamdpsingh/crash-replay-stress-tester/commit/3dc6d15504e14eada0c4869b55c05523708b4ac1) | 68 |
| 88 | [Earnings-Call Tone Tracker](https://github.com/iamdpsingh/earnings-call-tone-tracker/pull/2) | [`2f098b36fb`](https://github.com/iamdpsingh/earnings-call-tone-tracker/commit/2f098b36fb19f0de1b078b72ced2e6df7dc7d70f) | 66 |
| 89 | [Sector Correlation Heatmap](https://github.com/iamdpsingh/sector-correlation-heatmap/pull/2) | [`f89ee4d6a9`](https://github.com/iamdpsingh/sector-correlation-heatmap/commit/f89ee4d6a9ff51dc244216a58aea60497d36fe10) | 66 |
| 90 | [Dividend Cashflow Forecaster](https://github.com/iamdpsingh/dividend-cashflow-forecaster/pull/2) | [`dca745a444`](https://github.com/iamdpsingh/dividend-cashflow-forecaster/commit/dca745a444b9c1f1ff2e6779dc3b13299423c4f7) | 66 |
| 91 | [Order-Book Visualizer](https://github.com/iamdpsingh/order-book-visualizer/pull/3) | [`b829374af2`](https://github.com/iamdpsingh/order-book-visualizer/commit/b829374af2ea4fc0216c5ed3d038d23c810f1906) | 85 |
| 92 | [Backtesting Engine from Scratch](https://github.com/iamdpsingh/backtesting-engine-from-scratch/pull/2) | [`f362f926c9`](https://github.com/iamdpsingh/backtesting-engine-from-scratch/commit/f362f926c9874533f82e55c252c232d4b3ad8fd9) | 96 |
| 93 | [Option Pricer](https://github.com/iamdpsingh/option-pricer/pull/2) | [`2a23cb6358`](https://github.com/iamdpsingh/option-pricer/commit/2a23cb635899110c505db0e7f310057d4ec61f0a) | 77 |
| 94 | [Robust Strategy](https://github.com/iamdpsingh/robust-strategy/pull/2) | [`e88a3bcf4f`](https://github.com/iamdpsingh/robust-strategy/commit/e88a3bcf4fa5add337d38c648838659a4081a811) | 74 |
| 95 | [Risk Model](https://github.com/iamdpsingh/risk-model/pull/2) | [`74a1d20284`](https://github.com/iamdpsingh/risk-model/commit/74a1d20284ca0d6b580cc71e2f2ffb07de882816) | 74 |

Project 91 also validated a live BTC/USD snapshot of five levels per side. The optional terminal viewer keeps raw receipts local. Streaming continuity remains open.

## Workspace security and recovery reviews

These independent topic branches passed 1,164 tests across 15 local suites. The counts apply to the listed commits, which can have different base revisions from the earlier reviews. Do not add the earlier totals to these counts or treat a PR as a merged dependency.

Projects 81–83 require the original audit key for existing databases and a new backup destination. Projects 84–95 revalidate workspace grants and file privacy before protected operations and restore from a verified private copy. Eight regression cases failed on each of the previous 12 workspace implementations. The new tests also cover replacement of an external backup at SQLite open time.

| ID | Recovery review | Revision | Tests passed | Coverage |
|---|---|---|---:|---:|
| 81 | [Self-Improving AI Trading Agent](https://github.com/iamdpsingh/self-improving-ai-trading-agent/pull/3) | [`2ce6a83321`](https://github.com/iamdpsingh/self-improving-ai-trading-agent/commit/2ce6a833211688f9e64505828fbe20154fb8f431) | 129 | 91.29% |
| 82 | [Advanced RAG System](https://github.com/iamdpsingh/advanced-rag-system/pull/2) | [`c52e1220f3`](https://github.com/iamdpsingh/advanced-rag-system/commit/c52e1220f3ca1e29405c940ce166bc3c1c183d9d) | 39 | 91.80% |
| 83 | [Autonomous Research AI System](https://github.com/iamdpsingh/autonomous-research-ai-system/pull/3) | [`ce4bae4e3d`](https://github.com/iamdpsingh/autonomous-research-ai-system/commit/ce4bae4e3de44eba4c02b96920a5616b22049146) | 35 | 93.37% |
| 84 | [10-K Risk-Language Detector](https://github.com/iamdpsingh/10k-risk-language-detector/pull/3) | [`7c4cba15cd`](https://github.com/iamdpsingh/10k-risk-language-detector/commit/7c4cba15cdcc6d15a5b37285b1393c5a18695110) | 74 | 92.48% |
| 85 | [Insider-Trade Watcher](https://github.com/iamdpsingh/insider-trade-watcher/pull/3) | [`1b301cff26`](https://github.com/iamdpsingh/insider-trade-watcher/commit/1b301cff26fa1ad56520aa9a6908d34b7eaa78d1) | 77 | 93.10% |
| 86 | [Options Flow Scanner](https://github.com/iamdpsingh/options-flow-scanner/pull/3) | [`aef3a4210e`](https://github.com/iamdpsingh/options-flow-scanner/commit/aef3a4210efbde09767c745348feca15c944a213) | 77 | 92.91% |
| 87 | [Crash Replay Stress-Tester](https://github.com/iamdpsingh/crash-replay-stress-tester/pull/3) | [`96657e7947`](https://github.com/iamdpsingh/crash-replay-stress-tester/commit/96657e794781ba89d93f40a5e968c9e12e0749ac) | 78 | 93.04% |
| 88 | [Earnings-Call Tone Tracker](https://github.com/iamdpsingh/earnings-call-tone-tracker/pull/3) | [`14148cba9e`](https://github.com/iamdpsingh/earnings-call-tone-tracker/commit/14148cba9e3b0c1ff064cc2234f994bd98bf5f0d) | 76 | 92.71% |
| 89 | [Sector Correlation Heatmap](https://github.com/iamdpsingh/sector-correlation-heatmap/pull/3) | [`c5764d6d96`](https://github.com/iamdpsingh/sector-correlation-heatmap/commit/c5764d6d968a7cb94a049d4425c79ca1d3d2a090) | 76 | 92.73% |
| 90 | [Dividend Cashflow Forecaster](https://github.com/iamdpsingh/dividend-cashflow-forecaster/pull/3) | [`36561dc895`](https://github.com/iamdpsingh/dividend-cashflow-forecaster/commit/36561dc89558ed4da4ca42589388c0ba324c3403) | 76 | 92.65% |
| 91 | [Order-Book Visualizer](https://github.com/iamdpsingh/order-book-visualizer/pull/4) | [`ee2dcd3f42`](https://github.com/iamdpsingh/order-book-visualizer/commit/ee2dcd3f42b784b05b4d6c00ef76126fc91e7eda) | 78 | 92.75% |
| 92 | [Backtesting Engine from Scratch](https://github.com/iamdpsingh/backtesting-engine-from-scratch/pull/3) | [`1f4983ce1c`](https://github.com/iamdpsingh/backtesting-engine-from-scratch/commit/1f4983ce1c4782ff4740079e36ef07cabfdf10ab) | 103 | 91.23% |
| 93 | [Option Pricer](https://github.com/iamdpsingh/option-pricer/pull/3) | [`b7878fdab6`](https://github.com/iamdpsingh/option-pricer/commit/b7878fdab679de1e548a48f12837bdc8cd53c5ed) | 84 | 92.51% |
| 94 | [Robust Strategy](https://github.com/iamdpsingh/robust-strategy/pull/3) | [`398f0459f3`](https://github.com/iamdpsingh/robust-strategy/commit/398f0459f3e1772e6e28f9abee41caf5b445aab0) | 81 | 94.72% |
| 95 | [Risk Model](https://github.com/iamdpsingh/risk-model/pull/3) | [`95230c4c6d`](https://github.com/iamdpsingh/risk-model/commit/95230c4c6d5b3875f7fce0f4f61c6c1a406416da) | 81 | 92.20% |

[Project 83's separate bootstrap review](https://github.com/iamdpsingh/autonomous-research-ai-system/pull/2) passed 41 tests, including seeded full-array comparisons. This statistical change has its own revision. The recovery reviews do not establish full provider, research quality or operating acceptance.

## Filing and risk validation reviews

These revisions add styled Item 1A extraction, reviewed local Form 4 import and VaR coverage studies. Their Python 3.12 suites use synthetic evidence. The Form 4 and VaR command examples also ran in their source checkouts. Full acceptance remains open.

| ID | Review | Tested revision | Passed | Coverage | Remaining verification |
|---|---|---|---:|---:|---|
| 84 | [10-K Risk-Language Detector](https://github.com/iamdpsingh/10k-risk-language-detector/pull/4) | [`012bcb0844`](https://github.com/iamdpsingh/10k-risk-language-detector/commit/012bcb084403177b6bd6218e365f11eabcce739d) | 78 | 92.68% | Qualify Item 1A extraction and alignment on a reviewed real filing corpus. Add provenance for raw SEC capture and filing selection. |
| 85 | [Insider-Trade Watcher](https://github.com/iamdpsingh/insider-trade-watcher/pull/4) | [`35a485c8a6`](https://github.com/iamdpsingh/insider-trade-watcher/commit/35a485c8a6f6e053e37115775d151ae8dd1ef11e) | 86 | 90.46% | Qualify original Form 4 imports against real filings and add acquisition provenance and explicit amendment linkage. |
| 93 | [Option Pricer](https://github.com/iamdpsingh/option-pricer/pull/4) | [`3cc1f4f7c4`](https://github.com/iamdpsingh/option-pricer/commit/3cc1f4f7c4aa3b483a2e5782e36029c8a9a5dfe8) | 90 | 92.52% | Calibrate volatility surfaces against reviewed snapshots and extend convergence checks across the supported moneyness, expiry and settlement scope. |
| 95 | [Risk Model](https://github.com/iamdpsingh/risk-model/pull/4) | [`7f043934ba`](https://github.com/iamdpsingh/risk-model/commit/7f043934ba5b41c46252e9d34cfe87c08d1e7c1a) | 93 | 92.59% | Verify the VaR workflow on independently reconciled frozen portfolio outcomes. Extend validation to exception independence, ES and nonlinear exposure. |

## Installed workflow verification

All 15 clean wheels passed the documented smoke or CLI workflow on Python 3.12. See the [tested revisions and recovery evidence](../verification/installed-standalones-2026-12-09/REPORT.md).

## Backtester restart evidence

Project 92 can resume an immutable tape from a signed checkpoint without replaying its prefix. The [checkpoint PR](https://github.com/iamdpsingh/backtesting-engine-from-scratch/pull/4) passed 110 Python 3.12 tests at 91.76% coverage. The [tested revision](https://github.com/iamdpsingh/backtesting-engine-from-scratch/commit/2700f816975a65b5cb244976be755afa58ffc645) reproduced the full ledger and state hash at every cut of a tape containing a duplicate and a partial fill. A separate process resumed the saved file. Source and broader real-market accounting qualification remain open.

## Free inverse option activity evidence

Project 86's [Deribit review](https://github.com/iamdpsingh/options-flow-scanner/pull/4) screened a live keyless BTC response. The [tested revision](https://github.com/iamdpsingh/options-flow-scanner/commit/c817ad9b329afd287133fab5a8d4f2785a08301d) passed 85 Python 3.12 tests at 92.32% coverage. It preserves fractional venue amounts, labels delayed open interest, and excludes unusable rows. The original equity-chain workflow retains its separate semantics.

## Local stress, tone, sector and income workflows

Each workflow ran on its repository's synthetic data and passed its documented command and full Python 3.12 tests. The central record lists the remaining source and domain criteria for each project.

| ID | Review | Tested revision | Tests | Coverage |
|---:|---|---|---:|---:|
| 87 | [Same-session stress benchmark](https://github.com/iamdpsingh/crash-replay-stress-tester/pull/4) | [`61ce6186b6`](https://github.com/iamdpsingh/crash-replay-stress-tester/commit/61ce6186b69c388255854b1d503f137e8257fd67) | 81 | 92.75% |
| 88 | [Offline tone inference](https://github.com/iamdpsingh/earnings-call-tone-tracker/pull/4) | [`eaee4898e8`](https://github.com/iamdpsingh/earnings-call-tone-tracker/commit/eaee4898e8fcfe916c4f4f13ccd90e8d350171e7) | 84 | 92.70% |
| 89 | [Terminal heatmap and CSV](https://github.com/iamdpsingh/sector-correlation-heatmap/pull/4) | [`4eddc16f8b`](https://github.com/iamdpsingh/sector-correlation-heatmap/commit/4eddc16f8bee8150d0033563c3cb62c477b31419) | 78 | 93.31% |
| 90 | [Dividend cash reconciliation](https://github.com/iamdpsingh/dividend-cashflow-forecaster/pull/4) | [`48d391ec75`](https://github.com/iamdpsingh/dividend-cashflow-forecaster/commit/48d391ec7580db2a75ea47e971a691e32b776b68) | 79 | 92.82% |

## Paper execution, recovery and venue stream evidence

Paper trading reconciles simulated fills to the exact FIFO ledger. RAG verifies full snapshot bytes before restoring. The strategy workspace can apply signed reviewer decisions and roll back a prior selection. The order-book workflow validates every frame against the exchange checksum. Live BTC/USD and ETH/USD each supplied a verified snapshot and four updates. Venue data was not retained.

| ID | Review | Tested revision | Python 3.12 tests |
|---:|---|---|---:|
| 81 | [Exact cash-only paper execution](https://github.com/iamdpsingh/self-improving-ai-trading-agent/pull/4) | [`bb087bcb44`](https://github.com/iamdpsingh/self-improving-ai-trading-agent/commit/bb087bcb447098cec15133d14d8ba07e8e3198c6) | 133 |
| 82 | [Signed full database backup recovery](https://github.com/iamdpsingh/advanced-rag-system/pull/3) | [`3e8d35db8b`](https://github.com/iamdpsingh/advanced-rag-system/commit/3e8d35db8b9df6c30988a0cecf02237603faf24a) | 43 |
| 91 | [Checksum-verified Kraken WebSocket snapshots and updates](https://github.com/iamdpsingh/order-book-visualizer/pull/6) | [`4904c76a42`](https://github.com/iamdpsingh/order-book-visualizer/commit/4904c76a425965cd380b50b175b2075a25e2f078) | 99 |
| 94 | [Signed paper strategy review, activation and rollback](https://github.com/iamdpsingh/robust-strategy/pull/4) | [`18df54d1ad`](https://github.com/iamdpsingh/robust-strategy/commit/18df54d1adc7188d2a895becc8ac0290fb8c097b) | 88 |

## Research report verification

All 52 tests and 12 frozen deterministic benchmark tasks passed. The verifier rejects omitted hypotheses, invalid metrics and absent negative-results disclosure.

| ID | Review | Tested revision | Python 3.12 tests |
|---:|---|---|---:|
| 83 | [Complete research reports and negative evidence](https://github.com/iamdpsingh/autonomous-research-ai-system/pull/4) | [`492de2596c`](https://github.com/iamdpsingh/autonomous-research-ai-system/commit/492de2596c5c5089dd239f3303a2bc1f2f05d41d) | 52 |
