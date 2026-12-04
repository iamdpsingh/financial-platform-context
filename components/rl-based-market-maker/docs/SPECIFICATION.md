# Implemented training milestone

Status: component 79 in progress. This is an actual learned-policy research implementation with an explicitly simplified original synthetic market, not a reproduction of a high-fidelity exchange or a completed production market maker.

## Environment and accounting

One asset, one-unit fills, signed inventory bounded by a configured limit (1–10), integer cash/price ticks and fixed per-fill tick fees. Initial cash, initial midpoint, maximum pre-fill position notional, loss latch and final liquidation costs are explicit. Short inventory is allowed within the position bound; no funding, borrow fees or margin engine is implied. Each episode has 5–500 steps.

At each step the agent observes only current inventory, the sign of the previous midpoint movement and one of five elapsed-time buckets. Seven actions select symmetric tight/wide quotes, asymmetric inventory offsets, one-sided quotes or pause. Quote prices use the currently observed midpoint. A separately drawn next-price shock then influences synthetic arrival/fill probabilities: `min(1, liquidity * exp(-0.5 * offset) * (1 + toxicity * adverse_shock))`. This declared adverse-selection assumption is not a calibrated empirical model. Midpoint innovations are chosen from (-2,-1,0,0,1,2), plus an optional -1/0/+1 drift, with a floor of 10 ticks. Arrival draws are generated even for blocked/paused orders, keeping exogenous paths paired across policies.

Each simulated buy debits price plus fee and adds one inventory unit; each sell credits price minus fee and subtracts one unit. Quotes pass deterministic pre-fill inventory/notional/cash and latched-stop controls outside the policy. The notional limit is an admission check, not a guarantee that subsequent mark movements cannot exceed it. The loss latch prevents future fills; existing inventory remains exposed until terminal liquidation. A price gap can exceed the loss threshold, and a stressed signed inventory can leave a terminal deficit. This is a simulation liability, not broker credit or a guaranteed loss cap.

Final inventory is cash-settled at the final mark, minus declared liquidation cost and per-unit fee. Equity equals cash plus signed inventory times mark. Reward is the equity change minus `inventory_penalty * inventory_after_fills**2`, including terminal liquidation costs. Cumulative objective equals terminal P&L minus the sum of inventory penalties. Independent tests reconstruct cash, inventory, fees and terminal settlement from traces.

## Learning and evaluation

Actual epsilon-greedy tabular Q-learning updates `Q(s,a) += alpha * (reward + gamma * max Q(next) - Q(s,a))`, omitting bootstrapping at terminal states. Exploration decreases from 0.30 to 0.05. Training is capped at 200,000 transitions. State aggregation, fixed learning rates, partial observability and finite synthetic episodes do not establish the assumptions for an optimal-policy/convergence guarantee.

The artifact contains configuration, Q values, training seed identities, validation seeds, alpha/gamma, transition/visited-state-action counts, validation comparisons and a canonical SHA-256. Artifacts are JSON data, never pickle/code. The digest detects accidental changes; a party that can rewrite it can fabricate provenance. It is not a signature or proof that external training occurred.

Validation seeds are disjoint from training. Evaluation additionally rejects every training and validation seed, uses a frozen table and pairs the same exogenous scenarios across learned, inventory-skew and fixed symmetric policies. Reported means, paired standard errors and normal-approximation intervals describe supplied synthetic scenarios, not independent empirical market evidence. Multiple seeds are not equivalent to historical walk-forward testing. Recorded code/tests and reports identify runtime/source evidence; reproduce with the recorded runtime rather than assuming cross-version RNG guarantees.

`evaluate` allows declared stress overrides only for drift, liquidity and toxicity. All other policy/environment contract fields remain bound. Requests are strict data-only JSON, at most 1 MiB, with duplicate/nonfinite/unknown-field rejection. The CLI supports only `train` and `evaluate`; output has component ID 79, status and result. Invalid requests return exit 2 and a generic redacted error. The SDK exposes Config, train and evaluate.

## References and supported boundaries

- [Watkins and Dayan, Q-learning (1992)](https://doi.org/10.1023/A:1022676722315): algorithmic background; no finite-run convergence/optimality claim is derived here.
- [Spooner et al., Market Making via Reinforcement Learning (2018)](https://arxiv.org/abs/1804.04216): market-making/inventory-risk research context. This component uses its own simplified simulator and tabular representation, not the paper's simulator or tile-coding implementation.

The root actual-CLI integration exercises a historical learned synthetic quote decision through 59 admission, 48 paper fill and 50 reconciliation under the explicit adapter convention one tick = USD 0.01 and one lot = one unit. Its forced paper quote verifies contract/unit binding and risk denial, not queue equivalence, execution realism or learned-policy profitability. No historical replay, real-data calibration, production exchange connectivity, multi-asset controller, optimal hyperparameter search or empirical market skill is claimed.
