# Four standalone quantitative projects

User-confirmed additions on 2026-12-05. Each is an independent product with its own neutral repository name, project folder, source/test/release lifecycle and optional reusable interfaces for multiple consuming applications. ArthaVenture is one potential consumer; none is an ArthaVenture-owned subproject. Preserve original component IDs 01-83 and supplemental MDP-01–MDP-08; use QSP-01–QSP-04 for these new projects.

Implementation status: **NOT STARTED**. Initial publication provides detailed scope, acceptance, roadmap, proposed contracts, MIT/owner attribution and documentation validation, not working quantitative engines or verified financial/model performance. The [machine registry](../../standalone-quant-projects.json) and [combined standalone catalog](../../STANDALONE_PROJECTS.md) record actual repo URLs and source/setup evidence.

## QSP-01

**Backtesting Engine from Scratch** — [backtesting-engine-from-scratch](https://github.com/iamdpsingh/backtesting-engine-from-scratch). Separate YANTRIKA folder: `backtesting-engine-from-scratch`. Related existing responsibilities: 47, 61, 49, 51, 50.

Build an independently usable deterministic event-driven simulation engine with its core execution and accounting logic implemented from scratch.

### Full standalone scope

Own the event queue/clock, order lifecycle, explicit fill model, portfolio ledger, costs/actions and deterministic replay. Do not wrap Backtrader, Zipline, vectorbt or another engine and label it from scratch. General-purpose parsing/storage/scientific/test libraries may be reused with attribution; core simulation and accounting remain project-owned.

### Inputs and outputs

Inputs: Immutable point-in-time price/corporate-action/event tapes; historical universe and calendar snapshots; versioned strategy specifications; initial cash/positions; fees, spread, slippage, fill/latency and financing conventions; clock/seed and source-rights manifest.

Outputs: Replayable event/order/fill/cash/position traces, reconciled exact-decimal ledgers, strategy/benchmark equity curves, drawdown/turnover/cost metrics, assumption/coverage warnings and reproducible run artifacts.

### Failure behavior and acceptance

Future observations, same-bar causal violations, duplicate/conflicting events or fills, unpriced/delisted holdings, missing calendar/action mappings, stale risk state, invalid ticks/lots/FX and interrupted replay must reject or produce explicit unavailable/partial states. Research execution is simulation only.

- Independently calculate a small multi-fill cash/position/fee ledger; enforce conservation after partial fills, cancels, splits, dividends, shorts and multi-currency conversions under declared rules.
- Replay one immutable tape twice and across a checkpoint/restart; event and ledger hashes match and no fill/cash effect posts twice.
- A feature using future data, an order filled before its admitted decision time and a survivorship-biased historical universe fail explicit gates.
- Compare a held-out strategy with simple baselines using causal splits, realistic costs and all trial records; passing mechanics does not certify alpha.

### Next bounded task

Implement a deterministic event queue and one-instrument exact-decimal ledger with an independent reference oracle and temporal/order/fee/cancel tests.

## QSP-02

**Option Pricer** — [option-pricer](https://github.com/iamdpsingh/option-pricer). Separate YANTRIKA folder: `option-pricer`. Related existing responsibilities: 28, 27, 25, 80.

Build a standalone derivatives pricing and risk-analysis product with explicitly scoped model assumptions and reusable pricing interfaces.

### Full standalone scope

Start with independently verified European vanilla analytical pricing and bracketed implied-volatility inversion. Expand through an explicitly tested tree/PDE/Monte Carlo path for supported exercise/payoff types, then calibrated surfaces and scenario comparison. Model scope must be explicit; unsupported American/path-dependent products cannot silently use European assumptions.

### Inputs and outputs

Inputs: Versioned contract terms (style, payoff, strike, expiry, multiplier, exercise/settlement); spot/forward, rates/dividends and currency/day-count/compounding conventions; volatility surface or declared stochastic model parameters; timestamped market/calibration snapshots.

Outputs: Model-labeled price, Greeks, implied volatility, scenario/sensitivity grids and calibration residuals, with units, conventions, convergence/error diagnostics, provenance and reproducible model artifacts.

### Failure behavior and acceptance

Reject inconsistent units/dates/currencies, negative time-to-expiry, invalid quotes, arbitrage-bound violations, unbracketed implied volatility and failed calibration/convergence. Handle zero-expiry/zero-volatility limits explicitly; unstable Greeks and stale source inputs must remain visible.

- Analytical reference values, put-call parity, monotonicity/convexity and no-arbitrage bounds pass predeclared tolerances over normal and boundary cases.
- Finite-difference Greeks independently agree where differentiable; tree/Monte Carlo convergence and error estimates are reported rather than hidden.
- Price-to-implied-volatility round trips use independent brackets and reject impossible prices; initial/final calibration data and residuals are preserved.
- A contract style/model/convention mismatch or future/stale quote cannot produce an unlabeled valid price.

### Next bounded task

Define a versioned European vanilla contract and implement analytical prices plus an independent parity/boundary/finite-difference reference suite.

## QSP-03

**Robust Strategy** — [robust-strategy](https://github.com/iamdpsingh/robust-strategy). Separate YANTRIKA folder: `robust-strategy`. Related existing responsibilities: 33, 34, 35, 36, 37, 38, 39, 47, 49, 65, 67.

Build an independent strategy research and validation product that develops reproducible trading hypotheses and measures robustness instead of promising profitability.

### Full standalone scope

Begin with a transparent deterministic baseline strategy and a separate independently implemented verifier. Add causal walk-forward validation, parameter stability and perturbation tests, explicit purging/embargo where label overlap requires them, and controlled model research only with frozen protocols. The backtesting engine is an optional versioned consumer/producer, not an absolute-path import or a required sibling database.

### Inputs and outputs

Inputs: Point-in-time universes/features, immutable train/validation/untouched evaluation snapshots; falsifiable hypothesis/specification; signal/decision/execution lags; position sizing and risk constraints; costs/fees/financing; explicit search space, seeds and complete trial registry.

Outputs: Versioned strategy artifacts and explanations, independent signal/order/accounting audits, walk-forward/regime/stress/cost-sensitivity evaluations, baseline comparisons with uncertainty, accepted/rejected candidate records and reproducible research reports.

### Failure behavior and acceptance

Reject leakage, undeclared/overlapping evaluation, reused holdouts, omitted failed trials, unsupported causal claims, unrealistic zero costs and unqualified promotions. Exhausted research budgets or stale risk/approval state block admission. Adaptive/AI suggestions cannot approve themselves or grant live trading.

- Freeze the specification/data/selection protocol before held-out evaluation and retain every trial, including null/negative results.
- An independent verifier catches seeded look-ahead, off-by-one signal timing, sizing, fee and accounting defects without calling the strategy implementation.
- Report degradation under costs, latency, missingness, parameter changes and market regimes; compare conventional baselines with declared uncertainty.
- Only independently reviewed, versioned passing evidence permits a paper-research lifecycle transition; failed/stale evidence and rollback are enforced deterministically.

### Next bounded task

Write one falsifiable baseline strategy specification and an independent signal/accounting oracle, then create causal fixtures that fail on seeded leakage and cost errors.

## QSP-04

**Risk Model** — [risk-model](https://github.com/iamdpsingh/risk-model). Separate YANTRIKA folder: `risk-model`. Related existing responsibilities: 54, 53, 55, 56, 59, 63, 64, 52.

Build a standalone portfolio risk measurement and scenario-analysis product with independently verified calculations, explicit uncertainty and reusable versioned outputs.

### Full standalone scope

Start with transparent exposure and historical risk metrics plus independent small-case accounting. Add declared covariance/factor models, scenario/Monte Carlo methods and model validation with coverage/calibration tests. Risk estimates are not guarantees or execution permission; an independently configured deterministic policy/limit controller remains the admission authority.

### Inputs and outputs

Inputs: Timestamped reconciled cash/positions/valuations, currency/FX conventions, source/entitlement snapshots, historical factor/return panels, liquidity/concentration mappings and explicit scenario/horizon/confidence/calibration assumptions.

Outputs: Exposure/concentration summaries, volatility/covariance and portfolio risk contributions, VaR/expected shortfall under named conventions, stress/liquidity diagnostics, uncertainty/backtest reports, model version/data lineage and machine-readable admissibility warnings.

### Failure behavior and acceptance

Missing/stale marks, unsupported FX/units, invalid confidence/horizon, insufficient history, unstable/singular covariance, missing look-through coverage and regime/model drift must be visible and may block qualification. Unknown permissions, integrity failures and stale risk state fail closed for actions.

- Exact small portfolio exposure and P&L calculations agree with an independent accounting reference; correlated/canceling positions and multiple currencies use declared conventions.
- Historical VaR/ES quantile/tail conventions, confidence and sample counts are explicit; empirical coverage/backtesting and sensitivity are reported without claiming certainty.
- Independent analytical/toy scenario cases and seeded Monte Carlo checks validate conservation, signs, covariance behavior and reproducibility within declared tolerances.
- Unauthorized/future data is excluded before aggregation; missing or stale risk state cannot become an automatic approval or silently zero exposure.

### Next bounded task

Define a versioned position/price/FX snapshot contract and implement exact exposure plus historical VaR/ES reference cases with explicit missingness, permission and cutoff tests.

## Independent engineering and reuse requirements

Each project must run independently with documented inputs/configuration, a locked/reproducible environment, appropriate SDK/CLI or service surface, usable research/report interface, versioned contracts and explicit data/model/state ownership. Use original labeled offline fixtures, deterministic clocks, exact financial decimals, declared scientific tolerances, source/input/config/model/output hashes, permissions/rights and point-in-time filtering before retrieval/aggregation/model context. Version amendments and preserve prior views. Record exact tested source/commands/results, baselines, failed trials, limitations and operational recovery evidence before completion claims.

Inspect actual upstream exports, CLI help, examples and tests before choosing reuse/adapt/extend/refactor/replace. Existing 47/28/33-39/54 capabilities are potential reuse sources; they do not satisfy the full new products automatically. Do not silently duplicate canonical ledgers or assume package/contract equivalence. For QSP-01, general-purpose infrastructure libraries are permitted, but core event simulation/accounting must be project-owned from scratch rather than a thin wrapper around an existing backtesting framework.

Consumer-specific integration is opt-in and versioned. A package, process, service, repository and logical component are different boundaries. Never import a developer absolute path or share writable sibling databases. AI/model research may propose candidates; independent deterministic approval/risk controls govern admissibility. Live trading, funding, broker accounts, production services and model profitability are not authorized or established by adding/publishing these repos.

Detailed project-owned plans, contracts, roadmaps, security, contributions and agent handoff instructions are in each repository. Complete advanced-product acceptance remains open; docs validation or an early deterministic prototype does not close the full scope. Next cross-project implementation task: QSP-01 deterministic event/accounting kernel with an independent reference ledger.
