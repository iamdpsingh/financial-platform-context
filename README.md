# Financial Platform Context and Components

Shared context and canonical code for the **Global Financial Intelligence & Quantitative Trading Platform**. This repository is **public** by the user's explicit instruction on 2026-12-04.

## Repository structure

```text
financial-platform-context/
  components/               # Components 01–80, one folder per component
  tools/                    # Consolidated test and integration commands
  docs/                     # Research, plans, provenance and verification
  MASTER_SCOPE.md
  COMPONENT_REGISTRY.md
  ROADMAP.md
```

[Open the 80 component folders](components/) · [Full component registry](COMPONENT_REGISTRY.md)

Each component remains independently runnable with its own package, tests, configuration and MIT license. There are no nested Git repositories or submodules. The original 78 public repositories retain historical source/test evidence and are now archived following successful consolidated verification; their histories are not deleted. Earlier documentation/evidence describing a private context or separate 01–80 repositories records the previous arrangement.

The following full standalone projects remain in separate public repositories:

| ID | Project repository | Actual status |
| --- | --- | --- |
| 81 | [Self-Improving AI Trading Agent](https://github.com/iamdpsingh/self-improving-ai-trading-agent) | Implemented v0.3; full acceptance pending. Tested `5730c2621a6e`: 93 tests / 91.24% coverage on 3.12 & 3.13; [current fintech hardening](docs/verification/fintech-20261206/REPORT.md) |
| 82 | [Advanced RAG System](https://github.com/iamdpsingh/advanced-rag-system) | Implemented v0.2; full-project acceptance pending. Tested `a1f979d`: 11 tests / 91.70% coverage on 3.12 & 3.13 |
| 83 | [Autonomous Research AI System](https://github.com/iamdpsingh/autonomous-research-ai-system) | Implemented v0.2; full-project acceptance pending. Tested `00211f9`: 12 tests / 91.18% coverage on 3.12 & 3.13 |

Their [full-project acceptance requirements](docs/planning/standalone-ai-projects.md) cover independently usable functionality, evaluation, security, recovery, operations and documentation. A skeleton or bounded CLI demo does not close these projects.

## Current development status

**All 83 components have implementations and passing software gates; broader full-project acceptance for 81–83 remains pending.** The [2026-12-05 fix verification](docs/verification/antigravity-fixes-2026-12-05/REPORT.md) records 1,300 tests across 80 folders plus 53 standalone-project tests on each of Python 3.12 and 3.13 (2,706 test executions), locked lint/format/smoke/benchmark/audit/build gates, and four actual CLI integration workflows. The five review findings are fixed. Software checks and synthetic benchmarks do not alone establish the full standalone project requirements.

Components [79 — RL-Based Market Maker](components/rl-based-market-maker/) and [80 — Deep Hedging for Options](components/deep-hedging-for-options/) now implement actual learned policies, causal inference, immutable selection/evaluation protocols, independent accounting/risk checks, replay/path interfaces and real compatible adapters. Their candidate-quality gates both **rejected** the recorded models; software capabilities and model promotion are tracked separately. [Release evidence](docs/verification/components79-80/REPORT.md) retains all failures as well as test results.

The historical 79/80 release recorded 1,224 tests across the original 80 suites; the latest verification above supersedes that software-check count. Both clean-source Python 3.12/3.13 matrices, all four GitHub CI jobs, actual component integrations and browser/accessibility checks passed. The 79/80 research-software release scopes are complete; both recorded candidate models remain unapproved. The catalog identifies implemented folders; the registry is authoritative for verified completion. [Migration evidence](docs/migrations/components-consolidation/REPORT.md) and [earlier hardening](docs/verification/all-component-hardening-2026-12-04/REPORT.md) remain historical.

The subsequent [reference-model retraining](docs/verification/reference-retraining-2026-12-05/REPORT.md) publishes complete synthetic Ridge/GBM/MLP artifacts. Project 81 now has 35 passing tests on both Python versions; Ridge passed the unchanged synthetic acceptance gates and no reference model was activated. Real legacy-model migration requires the original data. The three standalone checkouts now sit directly under `YANTRIKA/`, alongside `Fintech - Components/`; their public repository URLs are unchanged.

## Development and verification

Python 3.12/3.13 and `uv` are required for these independently packaged Python projects. Run a component from its own directory, for example:

```sh
cd components/rl-based-market-maker
uv sync --locked --python 3.12
uv run python scripts/demo.py
uv run rl-based-market-maker run --file .local/evaluation-request.json
```

From this repository root, run all implemented component gates with isolated environments and coverage databases:

```sh
python tools/verify_components.py --python 3.12 --output /tmp/platform-gates-3.12 --jobs 3
python tools/verify_components.py --python 3.13 --output /tmp/platform-gates-3.13 --jobs 3
```

A clean Git checkout is required by default. `--allow-dirty` permits a development preview only. The summaries explicitly list pending IDs; successful implemented-folder checks do not mark unfinished components complete. Each implemented folder runs locked lint/format, its declared test/coverage gate, actual CLI smoke, available benchmark, resolved dependency audit and package build. `components.json` is the canonical folder catalog; legacy provenance is retained separately.

For actual cross-component workflows on the supported Linux/macOS command layout:

```sh
python tools/prepare_integrations.py --python 3.12
components/intelligence-command-centre/.venv/bin/python components/intelligence-command-centre/scripts/integration_platform.py --workspace components
python tools/integration_market_maker.py
```

Root GitHub CI repeats both suite matrices, actual CLI integration and browser/accessibility checks. Nested component workflow files retain gate declarations and historical provenance; GitHub runs the root workflows. No live trades or running public service deployment is included.

## Shared context and research

- [Master scope](MASTER_SCOPE.md), [registry](COMPONENT_REGISTRY.md), [roadmap](ROADMAP.md), [progress](PROGRESS.md) and [decisions](DECISIONS.md).
- [Architecture](ARCHITECTURE.md), [engineering](ENGINEERING_STANDARDS.md), [integration](INTEGRATION_STANDARDS.md), [security](SECURITY_STANDARDS.md) and [publication policy](PUBLICATION_POLICY.md).
- [Supplied quantitative ML/AI notes](docs/research/quantitative-ml-reference-2026-12-04.md): retained for relevant future development, with rankings/research claims distinguished from evidence.
- [FinceptTerminal](https://github.com/Fincept-Corporation/FinceptTerminal), [Machine Learning for Trading](https://github.com/stefan-jansen/machine-learning-for-trading), and [Awesome Quant](https://github.com/wilsonfreitas/awesome-quant): shared inspiration/research references, with reuse terms checked before importing external code/data.

TRĀYAK and separate financial-crime products remain outside this workspace. Potential downstream reuse does not rename this platform or authorize development of those external products here.

## Owner and license

Owned and maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/).

[MIT License](LICENSE). Owner/profile attribution is informational, not an extra license condition. Component folders and standalone projects preserve their own copies; third-party dependencies, datasets and examples retain their own terms.

## Supplemental independent market-data projects

Eight user-authorized projects (`MDP-01`–`MDP-08`) now have independently tested offline research cores in separate local repositories directly under YANTRIKA. They also expose versioned component outputs for the combined platform. See the [project plan and remaining advanced-product gates](docs/planning/standalone-market-data-projects.md), [machine registry](standalone-market-data-projects.json) and [verification](docs/verification/market-data-projects-v01/REPORT.md). The original 83 identities and canonical source folders remain unchanged. The eight repositories use neutral product names and are published separately; see the [standalone catalog](STANDALONE_PROJECTS.md) for canonical URLs and the four additional quantitative projects. Full-project completion remains separate from these first cores.

The four newly added independent products are [Backtesting Engine from Scratch](https://github.com/iamdpsingh/backtesting-engine-from-scratch), [Option Pricer](https://github.com/iamdpsingh/option-pricer), [Robust Strategy](https://github.com/iamdpsingh/robust-strategy) and [Risk Model](https://github.com/iamdpsingh/risk-model). Their [scope/acceptance plan](docs/planning/standalone-quant-projects.md) is published; runtime implementation is NOT_STARTED.

## Full standalone fintech projects 84–95

The twelve neutral-name fintech projects now have first-class entries in [MASTER_SCOPE](MASTER_SCOPE.md#11-standalone-fintech-project-components--8495), [COMPONENT_REGISTRY](COMPONENT_REGISTRY.md), [ROADMAP](ROADMAP.md) and the [full acceptance plan](docs/planning/standalone-fintech-projects.md), at the same level as 81–83. Current scope is 95; old IDs and MDP/QSP aliases are retained. Full-product qualification requires real evidence beyond repository setup or a bounded offline core.

## Current full standalone fintech work

The twelve independent projects are first-class components **84–95**, alongside 81–83 in the [main registry](COMPONENT_REGISTRY.md) and [roadmap](ROADMAP.md). Their offline domain engines and private run/recovery interfaces are verified; full fintech acceptance remains IN_PROGRESS. [Current evidence and gaps](docs/verification/fintech-20261206/REPORT.md) · [exact source pins/contracts](standalone-runtime-projects.json).

## Standalone-first and free-only direction — 2026-12-09

Complete all **15 standalone projects 81–95**, with proper documentation and their full acceptance evidence, before beginning ArthaVenture. The operating target is local releases using free public sources/free tiers; no paid service is required. Follow [completion order and gaps](docs/planning/standalone-completion-first.md), [free data policy](docs/planning/FREE_DATA_POLICY.md) and [machine completion state](standalone-completion.json). ArthaVenture remains on hold; passing bounded software checks does not close the full standalone requirements.

## Published standalone releases

[Install projects 81–95 from their 10 December 2026 releases](docs/releases/STANDALONE-2026.12.10.md).
