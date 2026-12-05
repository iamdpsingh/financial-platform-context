# Independent standalone project catalog

These **twelve independent products** each have a separate neutral-name public GitHub repository and a sibling folder directly under YANTRIKA. Each owns its source, tests, configuration, data/model/state boundaries and releases; multiple applications may consume deliberately versioned interfaces. **ArthaVenture is one possible consumer, not a product-name prefix or required runtime.**

Original component IDs 01–83 and archived source histories are preserved. The twelve standalone products are formal IDs 84–95 in the main scope, registry and roadmap; MDP-01–MDP-08 and QSP-01–QSP-04 remain aliases. Their repositories retain independent source/release/state ownership.

## Existing eight research products

The first offline research cores are implemented; full advanced-product acceptance remains IN PROGRESS. [MDP scopes and remaining gates](docs/planning/standalone-market-data-projects.md) · [source/contract registry](standalone-market-data-projects.json).

| ID | Independent public repository | Related component responsibilities | Current implementation |
| --- | --- | --- | --- |
| MDP-01 | [10k-risk-language-detector](https://github.com/iamdpsingh/10k-risk-language-detector) | 17, 6, 24 | Tested v0.1 offline core; full product in progress |
| MDP-02 | [insider-trade-watcher](https://github.com/iamdpsingh/insider-trade-watcher) | 18, 17, 72 | Tested v0.1 offline core; full product in progress |
| MDP-03 | [options-flow-scanner](https://github.com/iamdpsingh/options-flow-scanner) | 28, 25, 68 | Tested v0.1 offline core; full product in progress |
| MDP-04 | [crash-replay-stress-tester](https://github.com/iamdpsingh/crash-replay-stress-tester) | 61, 63, 51, 25 | Tested v0.1 offline core; full product in progress |
| MDP-05 | [earnings-call-tone-tracker](https://github.com/iamdpsingh/earnings-call-tone-tracker) | 20, 31, 73, 25 | Tested v0.1 offline core; full product in progress |
| MDP-06 | [sector-correlation-heatmap](https://github.com/iamdpsingh/sector-correlation-heatmap) | 29, 25, 54 | Tested v0.1 offline core; full product in progress |
| MDP-07 | [dividend-cashflow-forecaster](https://github.com/iamdpsingh/dividend-cashflow-forecaster) | 51, 25, 68, 72 | Tested v0.1 offline core; full product in progress |
| MDP-08 | [order-book-visualizer](https://github.com/iamdpsingh/order-book-visualizer) | 32, 43, 42, 61 | Tested v0.1 offline core; full product in progress |

## Four new quantitative products

Their independently runnable **offline domain engines and private research workspaces are verified**. Full standalone acceptance is IN_PROGRESS; current evidence distinguishes software reference tests from empirical model/financial qualification. [QSP scopes and acceptance](docs/planning/standalone-quant-projects.md) · [registration/source registry](standalone-quant-projects.json).

| ID | Independent public repository | Related component responsibilities | Required standalone focus |
| --- | --- | --- | --- |
| QSP-01 | [backtesting-engine-from-scratch](https://github.com/iamdpsingh/backtesting-engine-from-scratch) | 47, 61, 49, 51, 50 | Backtesting Engine from Scratch |
| QSP-02 | [option-pricer](https://github.com/iamdpsingh/option-pricer) | 28, 27, 25, 80 | Option Pricer |
| QSP-03 | [robust-strategy](https://github.com/iamdpsingh/robust-strategy) | 33, 34, 35, 36, 37, 38, 39, 47, 49, 65, 67 | Robust Strategy |
| QSP-04 | [risk-model](https://github.com/iamdpsingh/risk-model) | 54, 53, 55, 56, 59, 63, 64, 52 | Risk Model |

The backtesting engine's event simulation and accounting must be implemented from scratch, rather than wrapping another engine and relabeling it. Its neutral name avoids overwriting the existing archived `backtesting-engine` history. The pricer, strategy and risk model each have their own full independent requirements and acceptance plans; none is only a consumer-specific adapter.

## Publication and integration evidence

[Neutral naming/publication verification](docs/verification/standalone-publication-20261205/REPORT.md) records exact local/remote commits, visibility/license checks, the renamed cores' Python 3.12/3.13/package gates, documentation setup checks and the actual installed central consumer. Historical original-prefix evidence remains valid at the earlier tested commits and is not rewritten to pretend it tested the new identity.

The central eight-output contract is a scoped offline boundary. QSP domain cores are implemented; full semantic adapters/domain workflows remain pending; common transport metadata does not establish financial-semantic compatibility. Keep permissions/rights, point-in-time eligibility, exact money, independent model/financial checks and state ownership explicit. Repository publication grants no live execution authority.

Next task: close the project-owned domain-specific gaps in each acceptance report; implement explicit typed producer/consumer workflow adapters beyond the twelve-CLI consistency bundle. Source and release ownership stays in that repo, while reusable-component mappings and verified integration evidence are updated here.
