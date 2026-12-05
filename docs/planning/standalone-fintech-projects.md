# Full standalone fintech project components — 84–95

User clarification: 2026-12-05. These twelve projects are first-class full standalone fintech products and reusable components **at the same main scope/registry/roadmap level as 81–83**. Neutral names and separate public repos remain. Original IDs 01–83 are preserved; MDP/QSP identifiers remain transport/planning aliases, mapped below. Source ownership, full functional scope and acceptance are mandatory; passing an initial offline core is partial evidence, not a reduced product requirement.

The source/code catalog `components.json` still lists 01–80 canonical folders. Full project membership is in MASTER_SCOPE.md, COMPONENT_REGISTRY.md and standalone-fintech-projects.json; a standalone product is not copied into components/ merely to make its ID visible.

## Full standalone fintech acceptance

The following gates apply with the same authority and depth as projects 81-83. Each product must have independent installation, useful end-to-end workflows, appropriate SDK/CLI/API/research interfaces, versioned source/data/model/run state, explicit financial conventions, permissions and temporal filtering, reproducible independent evaluation, recoverable state, bounded operation and clear supported/unsupported scope. A registry link, skeletal CLI, synthetic demo, document checks or passing original component tests does not complete the project.

Financial values use exact decimal-string transport or explicitly declared tick/minor-unit contracts; scientific values need declared numerical tolerances and independent accounting/reference checks. Preserve instrument identity, currency/units, calendars/corporate actions, original/revised information, actual publication/capture and explicit cutoff/mode. Filter permissions/rights/time before retrieval, aggregation, caching or model context. Unknown permissions/integrity and stale risk state fail closed for actions.

Version financial/model semantics, migrate/retest affected consumers and retain historical evidence. Use immutable manifests and source/input/config/model/output hashes; actual capture must not be backdated. Stateful workflows need atomic receipts, idempotency/conflict behavior, bounded retry/cancel, versioned migrations, backup/restore and reconciliation evidence. Trust/host/clock limits must be explicit; hashes are not attestations of truth.

Evaluation must test actual required behavior, independent expected cases, adversarial/malformed/oversized/nonfinite inputs, denial/revocation, temporal/revision boundaries, determinism and error/recovery paths. For learned/interpreted claims, use frozen appropriately annotated data, held-out time windows, conventional baselines, all trials/negative outcomes, calibration/uncertainty and predeclared admission criteria. Synthetic correctness is not observed market skill. Appropriate usability/accessibility, measured workload/latency/resource/cost budgets, structured redacted telemetry, incident/recovery/release runbooks and reproducible packaging/deployment evidence are required at the declared operating scope.

Every project owns its source/configuration/state/releases and can run without a consuming application checkout. Optional integrations identify actual producer/consumer releases, schema/identity/unit/time/rights mapping, allowed loss, error/migration/rollback and real compatible fixtures. Never import developer absolute paths or share sibling writable databases. AI proposals cannot self-approve a model/strategy or bypass deterministic risk. No live financial action or production exposure is authorized by this development task.

## 84

### 10-K Risk-Language Detector

**Alias:** MDP-01 · **Independent repository:** [10k-risk-language-detector](https://github.com/iamdpsingh/10k-risk-language-detector) · **Full-project status:** IN_PROGRESS.

### Inputs

Two authorized original 10-K HTML documents for the same issuer, accession IDs, fiscal periods, acceptance/capture times and Item 1A boundaries.


### Outputs

A paragraph-aligned comparison with added, removed, moved and edited passages; sentence citations; hypothetical-to-reported review cues; reviewer decisions.


### Ownership and source gap

Component 17 supplies filing provenance; section extraction, paragraph alignment and risk-change review still need source inspection and domain assessment. This repository owns the comparison application, while 17 retains filing-ledger ownership.

Related ArthaVenture IDs: 17, 6, 24. Source gap assessment: ASSESSED for v0.1; broader gaps remain open. Inspect actual source pins, exports, examples and tests before choosing reuse/adapt/extend/refactor/replace. No SDK or CLI is assumed. This repo owns its application and private state; future integration uses versioned outputs and pins an actual tested release without writable cross-project databases.


### Independent acceptance

Synthetic filings with a misleading contents entry must select the body section. Moving a paragraph alone must not create a new-risk alert. Every change resolves to both passages; missing section boundaries produce unavailable output. A revision cannot rewrite an earlier cutoff view.

Language changes are research cues, not proof that a risk occurred or a compliance determination.


### Full functional delivery

Provide validated risk-section extraction across declared filing layouts, paragraph/sentence alignment with moved/new/removed/revised passages, cited comparison/review decisions and a usable issuer/year workflow. Keep disclosure changes and supported interpretations separate; evaluate section extraction and alert quality independently with reviewed filings.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 17, 6, 24. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 85

### Insider-Trade Watcher

**Alias:** MDP-02 · **Independent repository:** [insider-trade-watcher](https://github.com/iamdpsingh/insider-trade-watcher) · **Full-project status:** IN_PROGRESS.

### Inputs

Authorized Form 4/4-A XML or historical structured transactions, issuer and owner IDs, transaction codes, footnotes, amendments and availability/capture timestamps.


### Outputs

Issuer watchlists, distinct-owner counts, exact purchase values and evidence-linked alerts with explicit transaction windows and first eligible alert times.


### Ownership and source gap

Component 18 already owns insider purchase semantics. Inspect its actual exports before choosing shared reuse or extension; this repo owns the independent monitoring application, not a second canonical transaction ledger.

Related ArthaVenture IDs: 18, 17, 72. Source gap assessment: ASSESSED for v0.1; broader gaps remain open. Inspect actual source pins, exports, examples and tests before choosing reuse/adapt/extend/refactor/replace. No SDK or CLI is assumed. This repo owns its application and private state; future integration uses versioned outputs and pins an actual tested release without writable cross-project databases.


### Independent acceptance

Two purchases by A plus one each by B and C count as three officers. An example seven-calendar-day rule fires only when all three filings are eligible. Awards, duplicate rows and superseded amendments cannot inflate the count; code P alone cannot certify an open-market purchase.

Disclose private purchases and ambiguous joint owners; a reported cluster is not a trading recommendation.


### Full functional delivery

Provide source-qualified Form 4 transaction/owner parsing, officer/security/purchase classification, footnote/private/joint-owner semantics, revision-safe distinct-buyer clustering, first eligible alerts, watchlists and independently reproducible monitoring/replay. Distinguish actual reported transactions from inferred intent.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 18, 17, 72. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 86

### Options Flow Scanner

**Alias:** MDP-03 · **Independent repository:** [options-flow-scanner](https://github.com/iamdpsingh/options-flow-scanner) · **Full-project status:** IN_PROGRESS.

### Inputs

Timestamped authorized chain snapshots for one underlying/expiry with spot, contract identity, strikes, bid/ask, volume, open interest and IV; field-specific quote and OI dates.


### Outputs

Ranked volume/OI screens, saved configurable thresholds, stale/wide-quote exclusions and a same-expiry skew series with both selected strikes.


### Ownership and source gap

Component 28 owns derivatives conventions; chain acquisition/history, freshness screening and activity ranking need assessment. This repo owns the scanner workflow and uses versioned analytics/provider interfaces when available.

Related ArthaVenture IDs: 28, 25, 68. Source gap assessment: ASSESSED for v0.1; broader gaps remain open. Inspect actual source pins, exports, examples and tests before choosing reuse/adapt/extend/refactor/replace. No SDK or CLI is assumed. This repo owns its application and private state; future integration uses versioned outputs and pins an actual tested release without writable cross-project databases.


### Independent acceptance

600 volume divided by 200 OI is 3; missing/zero OI is unavailable. Put IV 0.28 minus call IV 0.23 is 5 percentage points. Record nearest 95%-spot put and 105%-spot call with deterministic ties; mismatched expiry, stale spot and unusable quotes are rejected.

Chain snapshots do not identify aggressive buyers, opening trades or multi-leg intent. Delayed quotes and prior-day OI must be labeled.


### Full functional delivery

Provide dated chain acquisition/snapshots/history for declared authorized sources, field-specific quote/OI timing, explicit threshold/universe/currency/expiry rules, usable activity/skew comparisons, stale/illiquid exclusions and independent numerical/coverage validation. Chain snapshots cannot infer aggressor/opening/multi-leg intent.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 28, 25, 68. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 87

### Crash Replay Stress-Tester

**Alias:** MDP-04 · **Independent repository:** [crash-replay-stress-tester](https://github.com/iamdpsingh/crash-replay-stress-tester) · **Full-project status:** IN_PROGRESS.

### Inputs

Adjusted daily price snapshots, fixed starting weights/capital, explicit study windows, currency, calendar, cost and dividend conventions; labeled synthetic curves for initial development.


### Outputs

Normalized equity curves, total return, peak-to-trough drawdown, peak/trough dates, recovery date or unobserved status, coverage and reproducible run manifests.


### Ownership and source gap

Components 61 and 63 own replay and stress capabilities. A buy-and-hold historical-path application still needs assessment; this repo owns its experiment/report workflow and must not duplicate ledger state owned by 51.

Related ArthaVenture IDs: 61, 63, 51, 25. Source gap assessment: ASSESSED for v0.1; broader gaps remain open. Inspect actual source pins, exports, examples and tests before choosing reuse/adapt/extend/refactor/replace. No SDK or CLI is assumed. This repo owns its application and private state; future integration uses versioned outputs and pins an actual tested release without writable cross-project databases.


### Independent acceptance

The synthetic curve 100,120,90,108 yields +8% return, -25% worst drawdown and -10% final drawdown; recovery is unobserved. Appending 121 yields +21%, unchanged worst drawdown and zero final drawdown. Missing inception history requires a labeled proxy or shortened window; adjusted returns cannot receive dividends twice.

Historical scenarios are not forecasts. Windows of different lengths, survival bias, costs and unavailable histories remain visible.


### Full functional delivery

Provide multi-asset fixed-allocation portfolio replay through explicit historical stress windows, exact holdings/cost/cashflow conventions, calendar/action/coverage checks, paths/drawdown/recovery and traceable benchmark/sensitivity reports. Avoid dividend double-counting and survivorship/proxy assumptions hidden as facts.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 61, 63, 51, 25. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 88

### Earnings-Call Tone Tracker

**Alias:** MDP-05 · **Independent repository:** [earnings-call-tone-tracker](https://github.com/iamdpsingh/earnings-call-tone-tracker) · **Full-project status:** IN_PROGRESS.

### Inputs

Authorized transcripts with issuer, speaker/role, section, publication/capture times; versioned sentiment model and tokenizer; aligned trailing price history.


### Outputs

Sentence-cited positive-minus-negative scores, executive/quarter summaries, section/speaker coverage, pre-call return comparisons and reviewable divergence flags.


### Ownership and source gap

Component 20 supplies transcript ownership and speaker evidence; longitudinal model scoring and comparable-speaker aggregation need assessment. This repository owns the tone-comparison application; audio stress component 21 is distinct.

Related ArthaVenture IDs: 20, 31, 73, 25. Source gap assessment: ASSESSED for v0.1; broader gaps remain open. Inspect actual source pins, exports, examples and tests before choosing reuse/adapt/extend/refactor/replace. No SDK or CLI is assumed. This repo owns its application and private state; future integration uses versioned outputs and pins an actual tested release without writable cross-project databases.


### Independent acceptance

Scores +0.32 to +0.08 produce a change of -0.24. Compare only eligible pre-call closes and disclose changed speaker/section mixes. Missing attribution, unsupported language and overlength inputs cannot be silently scored; negation examples receive manual evaluation before model-quality claims.

Sentiment measures wording, not deception or proven investment skill. Transcript/model access and excerpt redistribution require review.


### Full functional delivery

Provide rights-cleared comparable speaker/section transcripts, executed and versioned supported sentiment inference, sentence provenance, longitudinal same-executive comparisons, pre-call return alignment, reviewed negation/domain examples and independently frozen quality evaluation. Supplied probabilities remain only one validated input mode; they do not satisfy executed inference.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 20, 31, 73, 25. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 89

### Sector Correlation Heatmap

**Alias:** MDP-06 · **Independent repository:** [sector-correlation-heatmap](https://github.com/iamdpsingh/sector-correlation-heatmap) · **Full-project status:** IN_PROGRESS.

### Inputs

Same-currency sector proxy price snapshots with identical adjustment conventions, common sessions and at least 31 closes for a 30-return window.


### Outputs

Dated Pearson correlation matrices with window/count metadata, unavailable cells, fixed -1 to +1 display scale and optional 90-session comparison.


### Ownership and source gap

Component 29 owns cross-asset alignment/analytics. Inspect existing correlation behavior before sharing or extending it; this repository owns the standalone exploration application and 54 may consume qualified outputs.

Related ArthaVenture IDs: 29, 25, 54. Source gap assessment: ASSESSED for v0.1; broader gaps remain open. Inspect actual source pins, exports, examples and tests before choosing reuse/adapt/extend/refactor/replace. No SDK or CLI is assumed. This repo owns its application and private state; future integration uses versioned outputs and pins an actual tested release without writable cross-project databases.


### Independent acceptance

Nonconstant identical return series correlate at +1 and opposite series at -1 within a declared scientific tolerance. A constant series is undefined. Insufficient common observations stay unavailable; no forward fill across holidays or correlation on price levels.

Correlation is window-specific co-movement, not causality or a guaranteed diversification benefit.


### Full functional delivery

Provide declared sector/proxy universes, correctly adjusted/time/currency-aligned daily returns, rolling comparisons and usable readable matrices/charts with consistent scales, observation counts and undefined/missing cells. Review calendar gaps and constant series; correlation remains descriptive.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 29, 25, 54. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 90

### Dividend Cashflow Forecaster

**Alias:** MDP-07 · **Independent repository:** [dividend-cashflow-forecaster](https://github.com/iamdpsingh/dividend-cashflow-forecaster) · **Full-project status:** IN_PROGRESS.

### Inputs

Issuer dividend declarations, amount/currency, declaration/ex/record/payable dates, eligible holdings, corporate actions, historical regular/special payment labels and optional timestamped FX.


### Outputs

Payable-month calendars with holding-level gross cash, separate declared/estimated totals, entitlement assumptions, original currency and revision lineage.


### Ownership and source gap

Component 51 can account for paid dividends; evidence-backed declarations, entitlement assumptions and future income estimates need assessment. This repo owns forecasts; only reconciled actual payments may enter the canonical ledger through an explicit versioned integration.

Related ArthaVenture IDs: 51, 25, 68, 72. Source gap assessment: ASSESSED for v0.1; broader gaps remain open. Inspect actual source pins, exports, examples and tests before choosing reuse/adapt/extend/refactor/replace. No SDK or CLI is assumed. This repo owns its application and private state; future integration uses versioned outputs and pins an actual tested release without writable cross-project databases.


### Independent acceptance

A synthetic declaration of 0.91 per share for 100 eligible shares pays exactly 91.00 in the payable month, even when ex-date is in a different month. Missing payable dates stay unknown; special payments do not set recurring cadence. A later declaration replaces an estimate without rewriting a prior cutoff.

Forecasts are gross before tax; payments can change or stop. The PDF issuer example is not independently verified and is not imported as a live fact.


### Full functional delivery

Provide verified issuer declarations and holding/entitlement assumptions, revision-preserving declared versus estimated payable-month income, regular/special/currency distinctions and reconciliation against explicit actual payment evidence. A forecast cannot silently post portfolio cash or assume taxes/settlement/FX.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 51, 25, 68, 72. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 91

### Order-Book Visualizer

**Alias:** MDP-08 · **Independent repository:** [order-book-visualizer](https://github.com/iamdpsingh/order-book-visualizer) · **Full-project status:** IN_PROGRESS.

### Inputs

Labeled synthetic or rights-cleared venue snapshots/deltas, instrument and venue identity, source sequence IDs, receive/event times, depth coverage, tick/lot units and fixed render cadence.


### Outputs

Reconstructed book states and time/price/depth heatmaps with snapshot lineage, gap/resync markers and bounded depth coverage.


### Ownership and source gap

Components 42/43/61 own book/feed/replay semantics and 32 owns microstructure analytics. Inspect their contracts before reusing or extending reconstruction. This repo owns the capture/replay visualization application; no exchange or execution capability is implied.

Related ArthaVenture IDs: 32, 43, 42, 61. Source gap assessment: ASSESSED for v0.1; broader gaps remain open. Inspect actual source pins, exports, examples and tests before choosing reuse/adapt/extend/refactor/replace. No SDK or CLI is assumed. This repo owns its application and private state; future integration uses versioned outputs and pins an actual tested release without writable cross-project databases.


### Independent acceptance

A level quantity 4 followed by absolute replacement 7 becomes 7, then zero deletes it. Local sequence 503 followed by an update starting at 506 marks a gap and requires resync; duplicate events cannot double apply. Snapshot bridging is venue-specific; unseen depth is not zero liquidity.

Vanishing displayed size cannot distinguish cancellation from execution. The PDF Binance example does not adopt crypto coverage or authorize a live connector for ArthaVenture.


### Full functional delivery

Provide a persistent authorized venue-qualified snapshot/delta recorder, explicit sequence bridging/dedup/gap/resync, bounded replay/checkpointing and usable displayed-liquidity visualization/export. Preserve tick/lot/time/depth coverage and uncertainty; missing displayed quantity does not identify execution versus cancellation.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 32, 43, 42, 61. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 92

### Backtesting Engine from Scratch

**Alias:** QSP-01 · **Independent repository:** [backtesting-engine-from-scratch](https://github.com/iamdpsingh/backtesting-engine-from-scratch) · **Full-project status:** IN_PROGRESS; verified offline domain/workspace core, full acceptance open.

### Purpose and full standalone behavior

Build an independently usable deterministic event-driven simulation engine with its core execution and accounting logic implemented from scratch.

### Core capability and implementation ownership

Own the event queue/clock, order lifecycle, explicit fill model, portfolio ledger, costs/actions and deterministic replay. Do not wrap Backtrader, Zipline, vectorbt or another engine and label it from scratch. General-purpose parsing/storage/scientific/test libraries may be reused with attribution; core simulation and accounting remain project-owned.

### Inputs

Immutable point-in-time price/corporate-action/event tapes; historical universe and calendar snapshots; versioned strategy specifications; initial cash/positions; fees, spread, slippage, fill/latency and financing conventions; clock/seed and source-rights manifest.

### Outputs

Replayable event/order/fill/cash/position traces, reconciled exact-decimal ledgers, strategy/benchmark equity curves, drawdown/turnover/cost metrics, assumption/coverage warnings and reproducible run artifacts.

### Failure behavior

Future observations, same-bar causal violations, duplicate/conflicting events or fills, unpriced/delisted holdings, missing calendar/action mappings, stale risk state, invalid ticks/lots/FX and interrupted replay must reject or produce explicit unavailable/partial states. Research execution is simulation only.

### Independent acceptance

- Independently calculate a small multi-fill cash/position/fee ledger; enforce conservation after partial fills, cancels, splits, dividends, shorts and multi-currency conversions under declared rules.
- Replay one immutable tape twice and across a checkpoint/restart; event and ledger hashes match and no fill/cash effect posts twice.
- A feature using future data, an order filled before its admitted decision time and a survivorship-biased historical universe fail explicit gates.
- Compare a held-out strategy with simple baselines using causal splits, realistic costs and all trial records; passing mechanics does not certify alpha.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 47, 61, 49, 51, 50. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 93

### Option Pricer

**Alias:** QSP-02 · **Independent repository:** [option-pricer](https://github.com/iamdpsingh/option-pricer) · **Full-project status:** IN_PROGRESS; verified offline domain/workspace core, full acceptance open.

### Purpose and full standalone behavior

Build a standalone derivatives pricing and risk-analysis product with explicitly scoped model assumptions and reusable pricing interfaces.

### Core capability and implementation ownership

Start with independently verified European vanilla analytical pricing and bracketed implied-volatility inversion. Expand through an explicitly tested tree/PDE/Monte Carlo path for supported exercise/payoff types, then calibrated surfaces and scenario comparison. Model scope must be explicit; unsupported American/path-dependent products cannot silently use European assumptions.

### Inputs

Versioned contract terms (style, payoff, strike, expiry, multiplier, exercise/settlement); spot/forward, rates/dividends and currency/day-count/compounding conventions; volatility surface or declared stochastic model parameters; timestamped market/calibration snapshots.

### Outputs

Model-labeled price, Greeks, implied volatility, scenario/sensitivity grids and calibration residuals, with units, conventions, convergence/error diagnostics, provenance and reproducible model artifacts.

### Failure behavior

Reject inconsistent units/dates/currencies, negative time-to-expiry, invalid quotes, arbitrage-bound violations, unbracketed implied volatility and failed calibration/convergence. Handle zero-expiry/zero-volatility limits explicitly; unstable Greeks and stale source inputs must remain visible.

### Independent acceptance

- Analytical reference values, put-call parity, monotonicity/convexity and no-arbitrage bounds pass predeclared tolerances over normal and boundary cases.
- Finite-difference Greeks independently agree where differentiable; tree/Monte Carlo convergence and error estimates are reported rather than hidden.
- Price-to-implied-volatility round trips use independent brackets and reject impossible prices; initial/final calibration data and residuals are preserved.
- A contract style/model/convention mismatch or future/stale quote cannot produce an unlabeled valid price.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 28, 27, 25, 80. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 94

### Robust Strategy

**Alias:** QSP-03 · **Independent repository:** [robust-strategy](https://github.com/iamdpsingh/robust-strategy) · **Full-project status:** IN_PROGRESS; verified offline domain/workspace core, full acceptance open.

### Purpose and full standalone behavior

Build an independent strategy research and validation product that develops reproducible trading hypotheses and measures robustness instead of promising profitability.

### Core capability and implementation ownership

Begin with a transparent deterministic baseline strategy and a separate independently implemented verifier. Add causal walk-forward validation, parameter stability and perturbation tests, explicit purging/embargo where label overlap requires them, and controlled model research only with frozen protocols. The backtesting engine is an optional versioned consumer/producer, not an absolute-path import or a required sibling database.

### Inputs

Point-in-time universes/features, immutable train/validation/untouched evaluation snapshots; falsifiable hypothesis/specification; signal/decision/execution lags; position sizing and risk constraints; costs/fees/financing; explicit search space, seeds and complete trial registry.

### Outputs

Versioned strategy artifacts and explanations, independent signal/order/accounting audits, walk-forward/regime/stress/cost-sensitivity evaluations, baseline comparisons with uncertainty, accepted/rejected candidate records and reproducible research reports.

### Failure behavior

Reject leakage, undeclared/overlapping evaluation, reused holdouts, omitted failed trials, unsupported causal claims, unrealistic zero costs and unqualified promotions. Exhausted research budgets or stale risk/approval state block admission. Adaptive/AI suggestions cannot approve themselves or grant live trading.

### Independent acceptance

- Freeze the specification/data/selection protocol before held-out evaluation and retain every trial, including null/negative results.
- An independent verifier catches seeded look-ahead, off-by-one signal timing, sizing, fee and accounting defects without calling the strategy implementation.
- Report degradation under costs, latency, missingness, parameter changes and market regimes; compare conventional baselines with declared uncertainty.
- Only independently reviewed, versioned passing evidence permits a paper-research lifecycle transition; failed/stale evidence and rollback are enforced deterministically.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 33, 34, 35, 36, 37, 38, 39, 47, 49, 65, 67. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.

## 95

### Risk Model

**Alias:** QSP-04 · **Independent repository:** [risk-model](https://github.com/iamdpsingh/risk-model) · **Full-project status:** IN_PROGRESS; verified offline domain/workspace core, full acceptance open.

### Purpose and full standalone behavior

Build a standalone portfolio risk measurement and scenario-analysis product with independently verified calculations, explicit uncertainty and reusable versioned outputs.

### Core capability and implementation ownership

Start with transparent exposure and historical risk metrics plus independent small-case accounting. Add declared covariance/factor models, scenario/Monte Carlo methods and model validation with coverage/calibration tests. Risk estimates are not guarantees or execution permission; an independently configured deterministic policy/limit controller remains the admission authority.

### Inputs

Timestamped reconciled cash/positions/valuations, currency/FX conventions, source/entitlement snapshots, historical factor/return panels, liquidity/concentration mappings and explicit scenario/horizon/confidence/calibration assumptions.

### Outputs

Exposure/concentration summaries, volatility/covariance and portfolio risk contributions, VaR/expected shortfall under named conventions, stress/liquidity diagnostics, uncertainty/backtest reports, model version/data lineage and machine-readable admissibility warnings.

### Failure behavior

Missing/stale marks, unsupported FX/units, invalid confidence/horizon, insufficient history, unstable/singular covariance, missing look-through coverage and regime/model drift must be visible and may block qualification. Unknown permissions, integrity failures and stale risk state fail closed for actions.

### Independent acceptance

- Exact small portfolio exposure and P&L calculations agree with an independent accounting reference; correlated/canceling positions and multiple currencies use declared conventions.
- Historical VaR/ES quantile/tail conventions, confidence and sample counts are explicit; empirical coverage/backtesting and sensitivity are reported without claiming certainty.
- Independent analytical/toy scenario cases and seeded Monte Carlo checks validate conservation, signs, covariance behavior and reproducibility within declared tolerances.
- Unauthorized/future data is excluded before aggregation; missing or stale risk state cannot become an automatic approval or silently zero exposure.

### Release/evidence gates

All common standalone acceptance gates above apply, with independent functional/domain evaluation and appropriate recovery/usability/operations evidence. Record exact tested source, dataset/config hashes, commands, raw failures and supported limits. Do not mark full acceptance complete merely because the scoped release tests pass.

### Reuse and next task

Related original responsibilities: 54, 53, 55, 56, 59, 63, 64, 52. These are candidates until actual contract edges pass. Keep the independent repo's full roadmap and next bounded task current; central registry/roadmap status must reflect real evidence.
