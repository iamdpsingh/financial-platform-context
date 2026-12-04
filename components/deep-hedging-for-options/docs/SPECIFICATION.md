# Deep Hedging for Options — local research v0.1

## Supported product and numerical contract

One short European call or put, one tradable non-dividend-paying stock, a cash account and a uniform finite rebalance grid. Binary64 scientific values are used for training/hedging; this is not an exact-money settlement service. `Config` fields are strict: option (`call|put`), spot/strike (0.01–100000), maturity (0.001–2 years), rate (-0.1–0.2), volatility (0.01–1), optional declared drift (-0.5–0.5; default risk-free rate), steps (4–64), proportional cost_bps (0–1000), borrowing_spread (0–0.2), max_position (0.01–10 shares), max_notional (0.01–1000000), stop_loss (0.001–1000000), optional initial premium (0–1000000; otherwise Black–Scholes) and hidden width (4–32). Unknown fields, bool-as-number, nonfinite values and out-of-bounds work reject.

Synthetic paths follow exact-grid GBM log increments with declared drift/volatility using pinned NumPy PCG64 generator streams. Supplied path matrices have 2–2048 rows, steps+1 finite positive values per row (0.0001–1000000), and the configured initial spot. No silent price clipping or automatic calibration occurs. Zero volatility, dividends, American/path-dependent/multi-asset claims, stochastic-volatility calibration, borrow availability/margin and connected execution are outside this release.

A theoretical initial premium is an assumption, not a market quote or learned indifference price. The short liability is cash-settled at expiry with max(S-K,0) or max(K-S,0); expiry delta convention is 0.5/-0.5 at the strike. Reference price/delta/parity cases and component 28 pricing agree within documented binary64 tolerances.

## Self-financing ledger and independent controls

At each t the neural policy sees only log(S_t/K), remaining-time fraction, declared volatility*sqrt(remaining time), and previous position/max_position. Two tanh hidden layers and a bounded tanh output propose a stock holding. An independent projection outside policy selection enforces absolute position and current-price notional capacity; nonfinite proposals reject. At the current observation, a latched loss condition based on cash+stock mark minus the theoretical liability mark forces target zero and keeps subsequent targets zero. The current mark is not future payoff data.

For target h, prior h_prev, spot S and k=cost_bps/10000: trade=h-h_prev; cost=k*S*abs(trade); cash_after_trade=cash-trade*S-cost. Cash accrues exp((r+borrowing_spread)*dt) if negative, otherwise exp(r*dt). Final holdings are liquidated at final spot, charged k*S_T*abs(h_last), and the option payoff is deducted. Terminal inventory is zero. Reports retain P&L, trading/liquidation costs, funding flows, turnover, stop/limit diagnostics and the first-path full ledger trace when requested.

The admission limits are rebalance-time limits, not an intraperiod gap guarantee. A short liability and hypothetical funding can leave a negative terminal cash/P&L; the latch does not cap option loss. Cash borrowing is a declared simulation convention, not secured broker credit. No fixed commissions, market impact, dividends, asynchronous fills or actual margin agreement are inferred.

## Actual neural optimization and provenance

The objective is mean-square terminal P&L error relative to the declared initial premium. This is a replication-error risk objective, not an estimate of a universal optimal price. Analytical reverse-mode derivatives run through all trades, costs, piecewise funding and previous-position policy features. Independent central finite differences test parameters across both hidden layers/output, including funding and transaction costs. Piecewise projection/absolute-value/latch derivatives use the current active branch; no differentiability or global optimality at boundary switches is asserted.

Seeded initialization, fresh training-path batches and Adam updates produce actual trained weights. Training work is capped at 8,000,000 transitions; epochs 2–1000, batch_size 8–1024 and learning_rate 0.00001–0.1. Validation uses 2–8 distinct seeds and selects the lowest validation-MSE checkpoint among the initial network and every 10th/final epoch. Every checkpoint's validation/training score is retained; final seeds never enter that selection. Artifacts contain algorithm/objective/configuration, finite bounded weights, initialization/training/validation provenance, transition count, all checkpoint history, chosen epoch, final seed hash, fixed final paths-per-seed and quality threshold.

The canonical hash binds JSON content; it is not a signature or proof that another operator actually trained the model. Host/filesystem/data assertions are trusted. Initial weights are reproducible under the locked generator/runtime; cross-version/vendor floating-point training equivalence is not guaranteed.

## Frozen evaluation and quality gates

`evaluate` accepts a validated artifact, 2–32 unique seeds disjoint from initialization/training/validation, count 2–1024 per seed and optional declared stress overrides for volatility, drift, cost_bps or borrowing_spread. Work is capped at 1,000,000 path transitions. All learned/delta/unhedged policies see identical paths and the same costs, funding and risk limits. The report includes P&L distributions, mean/stdev/RMSE/MSE, fractional-tail loss ES95, costs/funding/turnover and risk diagnostics. Paired seed-level MSE improvements (delta MSE minus neural MSE) get a descriptive normal-approximation interval.

`assess` additionally requires the frozen final-seed commitment and exact bound final path count. Promotion requires the lower interval bound >= the predeclared threshold, an actually trained selected checkpoint and no independent risk violations. Both success and rejection are explicit; live_routing_allowed is always false. Repeated deterministic reproduction is supported, not an externally attested one-time unseen test. More/other seeds or path counts cannot be substituted into this assessment after observing results.

The recorded fixed release experiment has 200 epochs, 256 paths per training batch, 20 steps, width 12, seed 1000, validation seeds 900000–900003 and final seeds 3000000–3000007 with 256 paths each. It selected epoch 200, but its final gate **rejected** the model: mean MSE 1.5997956958 versus delta 0.7186567142; improvement lower bound -0.9594785823. All normal/stress data and the failed decision are retained. No post-test retuning was used to turn this into a positive claim.

## Interfaces and supplied-data contract

The data-only JSON CLI accepts at most 2 MiB, rejects duplicate/nonfinite keys/constants and unsupported fields/actions, and emits component_id=80, status and result. Rejected requests return generic redacted errors with exit 2. No executable models, eval, pickle, plugins or network providers are accepted.

- `train`: config and bounded optimizer/provenance arguments described above; returns the full artifact.
- `evaluate`: artifact, evaluation_seeds, optional count/scenario/trace.
- `assess`: artifact, final_seeds, optional count that must match final_path_count.
- `evaluate_paths`: artifact, dataset, optional trace. Dataset has source={id,kind:synthetic|observed,rights}, partition=`test`, uniform times exactly 0..maturity, distinct path_ids and numeric paths. Source authenticity/rights and absence from other private experiments are caller assertions, not certified by the parser/hash.
- `hedge`: artifact, observation, optional max_age_seconds (0.001–3600, default 5). Observation has spot, remaining_years, previous_position, cash, risk_stopped and aware ISO observed_at/available_at/decision_at. Require observed<=available<=decision and age within the bound. Return the frozen policy's bounded target/trade, model/observation hashes, liability mark, risk status and settlement_due at expiry. All proposals require external quality/risk checks and allow simulation only. At expiry target is zero; the API itself does not settle external accounts.

The real root integration checks the same first hedge through the actual CLI, compares premium with 28, and routes a **quantized simulation fixture** through 59/48/50 with a declared centi-share lot convention. Decimal rounding toward zero, risk admission, cash/reconciliation and next-order kill denial pass. This tests schema/unit/risk binding, not physical market fills, quality approval or equality between a fractional hedge and its rounded paper lots.

## Primary references

[Bühler, Gonon, Teichmann and Wood, Deep Hedging (2018)](https://arxiv.org/abs/1802.03042) supplies research context for learned policies under frictions. This release uses its own NumPy MLP/quadratic error implementation, not the paper's full portfolio framework or claimed performance. [NumPy's generator documentation](https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.standard_normal.html) defines the sampling API. No third-party implementation or dataset is imported by reference alone.
