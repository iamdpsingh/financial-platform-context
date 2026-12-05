# Standalone naming, publication and four-project registration

State: DONE for neutral naming/publication and QSP registration; full product implementations/acceptance remain separately tracked

## Authorized outcome

The user corrected the eight MDP projects to neutral standalone product names, explicitly requested separate GitHub publication, and added four standalone reusable projects: a backtesting engine from scratch, an option pricer, a robust strategy and a risk model. Publish twelve separate public MIT repositories following the existing public-project/owner policy, with sibling project folders directly under YANTRIKA. Details belong in financial-platform-context; ArthaVenture remains only one potential consumer.

## Inputs, output and placement

Base central source: `445c0ec4645f2dc0ee2fe4f7f066dfb42d556b76`, clean branch `codex/market-data-project-cores` with existing draft PR #1. Eight local source commits and prior offline evidence are in the supplemental registry. Preserve histories and original component IDs 01-83. Existing archived backtesting-engine is historical and must not be reused/modified; use backtesting-engine-from-scratch. New names: option-pricer, robust-strategy, risk-model. New four receive stable QSP-01–QSP-04 IDs and honest NOT_STARTED implementation status.

## Files and migrations

Move eight local folders; rename distribution, installed CLI and Python module identifiers, project URLs and current docs/CI/tests. Retain historical evidence at its original tested commit. Rebuild environments/locks, rerun package/CLI and permission/temporal gates and update tested pins/hashes. Update central contract-consumer neutral-name validation, registries, independent ownership guidance, scope/progress/roadmap, documentation and publication evidence. Update ArthaVenture's existing consumer references without committing unrelated dirty work. Four new repos contain independently scoped plans, MIT attribution, contribution/security/handoff instructions and documentation validation; no runtime is invented.

## Failure and acceptance

Check all target local/remote names before mutation. Preserve code/history, private state and existing credentials; do not force-push, overwrite repositories or publish runtime data. All twelve public remotes must resolve and match the pushed local commit; eight renamed core suites and real central consumer must pass. New four must expose clear own inputs/outputs, failure/permission/temporal acceptance, standalone use and reuse boundaries, from-scratch/backtest requirements, roadmap and NOT_STARTED status. Source hashes/commands/results and one next task must be retained. No live activity, production release or model/strategy profitability is authorized or claimed.

## Check commands

Each renamed repo: uv lock; uv sync --locked --python 3.12; locked Ruff lint/format; pytest coverage >=90%; schema/example/CLI smoke; uv build --no-build-isolation. Repeat functional suites on Python 3.13 in temporary Work-volume environments; inspect and retain resolved lock changes. Central: unittest consumer tests, actual eight-CLI bundle, tools Ruff checks, local links/whitespace and remote visibility/SHA checks. New four: python3 tools/validate_docs.py and git diff --check, locally and in hosted CI. ArthaVenture: python3 tools/validate_docs.py and git diff --check. Record failures rather than infer passes.

Next task: implement QSP-01's from-scratch deterministic event/accounting kernel with independent reference-ledger and temporal/permission tests after a bounded implementation brief.
