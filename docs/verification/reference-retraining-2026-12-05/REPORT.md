# Reference model retraining and storage cleanup — 2026-12-05

User request: retrain incomplete model artifacts and reclaim more disk space where possible.

No persistent legacy Project 81 model database or private training dataset was found in the workspace. The earlier incomplete records were disposable review/test fixtures. **No user-trained legacy records were migrated.** Fresh reference versions of all three model families were trained instead, with explicit synthetic provenance and no activation.

## Trained artifacts and acceptance

[Published model bundle and loading instructions](https://github.com/iamdpsingh/self-improving-ai-trading-agent/tree/51c73d57e93d10f5f240f4f2ca66ee2a369ea49e/examples/retrained-reference-2026-12-05) · [Reproducible training script](https://github.com/iamdpsingh/self-improving-ai-trading-agent/blob/51c73d57e93d10f5f240f4f2ca66ee2a369ea49e/scripts/retrain_reference.py).

- Ridge, histogram GBM and PyTorch MLP were fitted on 400 fresh original synthetic bars, seed `20261205`, with chronological train/validation/holdout splits. Dataset and holdout identities, file hashes and outcome flags are in [manifest.json](manifest.json).
- Complete learned state, preprocessing and output transforms are stored as data-only JSON. All three predictors reproduce fitted-model validation predictions in fresh Python interpreters (`atol=rtol=1e-5`).
- The existing default acceptance thresholds were unchanged: validation Sharpe improvement ≥0.10, DSR ≥0.80, holdout Sharpe ≥0.0, stress drawdown ≤0.25 and default independent risk limits. Selection used validation only; only the selected candidate was scored on holdout.
- Ridge passed the synthetic acceptance gates. GBM and MLP remain reference predictors without holdout approval. **No reference model was promoted.** The dedicated private reference registry contains a `validated` Ridge candidate, matches the exported artifact, passes audit verification and has no deployment.
- The exported bundle, including loading instructions, is approximately 220 KiB, and private reference state is approximately 44 KiB. No new dependency environment was created.

## Verification

- **35 tests passed**, 93.64% source coverage, locally on Python 3.12: [raw output](tests-3.12.txt).
- Ruff lint and formatting passed. Both Python 3.12 and 3.13 GitHub CI jobs passed all declared unit/coverage/smoke/benchmark/audit/build gates at source `51c73d5`: [CI run](https://github.com/iamdpsingh/self-improving-ai-trading-agent/actions/runs/47477425027), [job/step results](ci-results.json).
- Five new regression cases verify the actual published predictors' hashes/predictions and rejection of existing output/state paths.
- All ten JSON outputs reproduced exactly using the committed script: [reproduction check](reproduction.txt). This is repeatability of the frozen experiment, not a second independent model-quality evaluation.
- The actual standalone 82→83→81 workflow passed at the new local folder layout: [output](integration.txt). Its temporary integration fixture is separate from the unpromoted reference artifacts and is automatically removed.
- The committed context/path-launcher update at `ae56269` passed all four GitHub jobs: both 80-component matrices, Linux actual integrations and browser/accessibility checks. [CI run](https://github.com/iamdpsingh/financial-platform-context/actions/runs/47478287116), [job results](context-ci-results.json). The follow-up annotation and roadmap path correction change documentation only.

## Changed local paths

The user moved `self-improving-ai-trading-agent`, `advanced-rag-system` and `autonomous-research-ai-system` directly under `/Volumes/Work/Data Engineer Projects/YANTRIKA/`. The context checkout remains under `YANTRIKA/Fintech - Components/`.

Updated generated Python environment path bindings to preserve the existing installations without dependency downloads. The integration launcher now supports the sibling layout and the earlier nested layout. No user folders were moved back, and no source or model state was deleted. The directory move interrupted the reproduction comparison; the outputs were found at the new path, verified unchanged and the scratch copy removed.

## Additional cleanup

Removed unused downloaded npm execution packages and cached Puppeteer browser binaries, skipping entries referenced by running processes. This reclaimed approximately **1.2 GB**, bringing observed system-disk free space to **39.1 GB**. Active Codex runtime caches, project working environments, datasets, source, model state and saved reports were preserved. The training reproduction scratch directory was also removed.

Future verification instructions now require bounded resource use, temporary large environments on the Work volume, and cleanup after collecting evidence.

## Meaning of pending full-project acceptance

Passing software tests establishes behavior for tested implementations. Industrial-project acceptance additionally requires evidence against all agreed product workflows, independent real-data/model or research-quality evaluations, permission/isolation boundaries, recovery and workload/operational criteria. Those broader requirements for 81–83 remain pending; this synthetic reference experiment does not certify full project or platform completion. Real legacy-model retraining requires the original authorized dataset and fresh evaluation data.
