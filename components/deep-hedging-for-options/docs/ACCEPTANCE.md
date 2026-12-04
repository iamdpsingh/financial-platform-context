# Functional acceptance — local research v0.1

The release implements actual neural hedging and verifies the predeclared [79/80 release contract](../../../docs/planning/components79-80-release-contract.md). Final source-specific gates are recorded centrally before component completion is marked.

- Train a two-hidden-layer neural policy with actual self-financing P&L backpropagation; choose checkpoints on validation only; retain every score and model/split provenance.
- Verify gradients against independent finite differences, call/put reference values/parity/expiry and cash/cost/funding/terminal accounting against independent calculations.
- Expose bounded, fresh and causal per-observation hedge inference and frozen seed/path evaluation, plus supplied test paths with explicit source/time/rights contracts.
- Enforce independent position/notional/loss controls; test malicious proposals, stale/future data, malformed artifacts, split reuse, changed final commitments/path counts and resource limits.
- Compare delta/unhedged baselines and report full error/cost/funding/tail/stress distributions; preserve negative outcomes.
- Exercise actual installed CLI smoke, declared CPU benchmark, locked audit/build, Python 3.12/3.13 coverage >=90%, and actual 28/59/48/50 adapter checks through root CI.

## Scientific outcome and scope

The candidate **failed** the frozen synthetic improvement gate. Its neural weights trained and validation MSE fell substantially, but the final mean MSE is 1.5997957 versus 0.7186567 for delta. This is a correctly rejected research candidate, not a qualified hedge or live trading model. No target was weakened after seeing final results. Software completion verifies the working training/inference/evaluation/rejection capabilities; it does not override model failure.

Real data calibration, empirical superiority, broader option/asset families, dividends/borrow/margin agreements, institutional throughput and production/live deployment are separate scopes. The supplied-data interface supports independent future evaluation without claiming that arbitrary historical inputs have validated rights/authenticity or are genuinely untouched. Source-specific results, raw commands and remaining empirical limits are retained in the root completion evidence.
