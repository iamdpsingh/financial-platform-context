# Functional acceptance — local research v0.1

The release implements and tests the predeclared [79/80 release contract](../../../docs/planning/components79-80-release-contract.md). Final source-specific gates are recorded centrally before marking completion.

- Actual seeded Q-learning with trained Q tables and versioned JSON artifacts; retain the original prototype as historical evidence.
- Recorded bounded validation-only search with all trials, frozen selected-model/protocol hashes, committed final seeds, explicit failed/successful quality gates and leakage/consistency rejection.
- Causal supplied-event replay with strict chronology/availability/provenance/rights declarations, three policy comparisons, explicit queue-ahead, delayed replacements, post-only/risk denials and final settlement.
- Fresh one-observation quote proposals, integer ledger/terminal accounting, independent position/notional/cash/loss checks and stop-state propagation requirements.
- Independent reference/negative/causality/queue tests, exact installed CLI smoke, bounded benchmark, locked audit/build and Python 3.12/3.13 coverage >=90%.
- Actual 61→79 replay, existing 79→59→48→50 paper/risk/reconciliation and next-quote kill denial, plus root all-component CI.

## Model promotion is a separate outcome

The final selected candidate **failed** its predeclared improvement gate: normal mean objective 81.0931 versus inventory-skew 89.0326; lower improvement bound -12.9290913 < 0. The component must retain the rejection and must not present this as a promoted strategy. Every release trial and final/stress result is saved, with no after-test threshold change or positive-result cherry-picking.

Software completion verifies that the training, inference, replay, assessment and rejection capabilities work as specified. It does not imply profitable adaptation or close empirical calibration, real licensed-data model training, venue-quality queue/latency simulation, multi-asset control, connected market deployment or industrial live trading. Historical replay supports the declared supplied data contract; the included fixture is synthetic and rights/authenticity claims for external inputs remain caller assertions.
