# Components 79/80 — research software release verification

Date: 2026-12-04 (Asia/Kolkata). All required clean-source and GitHub CI gates passed; the documented research-software scopes are complete. Completion is limited to the [predeclared release acceptance](../../planning/components79-80-release-contract.md), not full empirical/production capability.

## Implemented scope

- **79:** actual seeded Q-learning, 24 recorded validation-only trials, immutable final-seed/threshold commitments, frozen approved/rejected assessment, supplied chronological top-of-book/aggressor replay with queue-ahead/delayed post-only replacement and independent ledger/risk controls, plus fresh one-observation quote proposals.
- **80:** actual two-hidden-layer neural training through self-financing trades/funding/costs, independent gradient/reference/ledger checks, frozen validation-selected checkpoint and final seed/path-count commitments, delta/unhedged comparisons and complete error/cost/tail distributions, supplied-path evaluation and fresh bounded hedge proposals.
- Actual integrations cover 61→79 replay, 79→59→48→50 and 80→28/59/48/50, including pricing agreement, explicit tick/centi-share conversions, commitment denials and kill denial. They use isolated synthetic accounts and do not approve candidate models or market realism.

## Frozen model outcomes — both rejected

79: final objective 81.0931 vs inventory-skew 89.0326; paired improvement lower bound -12.9290912879 < 0, gate false. [All trials/selected policy](../../../components/rl-based-market-maker/docs/selected-policy.json) and [normal/stress/replay results](../../../components/rl-based-market-maker/docs/release-evaluation.json) remain visible. No final-test results entered validation selection.

80: mean final MSE 1.5997956958 vs delta 0.7186567142; improvement lower bound -0.9594785823 < 0, gate false. [Trained model/history](../../../components/deep-hedging-for-options/docs/release-model.json) and [normal/stress results](../../../components/deep-hedging-for-options/docs/release-evaluation.json) retain all outcomes. Final seed identities and per-seed path counts were frozen before assessment.

These are functioning research components that reject underperforming candidates, not qualified market-making/hedging strategies. Hashes are integrity bindings, not authentication, certified source rights or independent proof of unseen data. All examples are original synthetic data; supplied observed-data interfaces do not establish empirical calibration. No live trades, public service deployment or industrial operating scale is claimed.

## Targeted and development-preview evidence

The latest targeted suites pass 109 tests / 98.19% coverage (79) and 95 tests / 98.80% coverage (80). A development preview before the final two artifact-consistency tests passed all 80 folder gates on Python 3.12/3.13 with 1,222 tests per version; those dirty previews are not clean-source release evidence. Final source-specific checks must include the latest 1,224 tests across all 80 folders.

## Final source-specific gates

Tested source: `0b7f7719280ed3f9187b490f66bce4d686effcbd`. All **80 component folders and 1,224 tests per Python version** passed on Python 3.12/3.13, locally and in [GitHub CI](https://github.com/iamdpsingh/financial-platform-context/actions/runs/47363618075). This is 2,448 local test executions plus 2,448 CI executions. No component folder was skipped. All declared coverage thresholds, lint/format, actual CLI smoke, available benchmarks, resolved dependency audits and package builds passed. Four CI jobs passed: both suite matrices, actual integration and browser/accessibility.

[Local 3.12](local-3.12.json), [local 3.13](local-3.13.json), [CI 3.12](ci-3.12.json), [CI 3.13](ci-3.13.json), [full CI run](github-run.json) and matching `*-raw.tar.gz` archives retain commands/results/source identities without virtual environments/build output. The [fresh actual learned-component integration](integration-learned-components.txt) also passed locally after the source was committed.

79: **109 tests / 98.19%**. 80: **95 tests / 98.80%**. Both software scopes satisfy the recorded implementation/verification contract, while both selected models remain unapproved. Source-specific evidence does not close the three full industrial projects 81–83, certify observed-data rights or assert profitable/live-deployed strategies. Subsequent updates change only root documentation/evidence; component code, data and workflow remain exactly as tested.
