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
| 81 | [Self-Improving AI Trading Agent](https://github.com/iamdpsingh/self-improving-ai-trading-agent) | Completed v0.2 standalone (`241e19c`) — Python SDK/CLI/FastAPI, 3 tests / 92.17% cov, benchmark PASS |
| 82 | [Advanced RAG System](https://github.com/iamdpsingh/advanced-rag-system) | Completed v0.2 standalone (`632b6c1`) — Python SDK/CLI/FastAPI, 2 tests / 91.33% cov, benchmark PASS |
| 83 | [Autonomous Research AI System](https://github.com/iamdpsingh/autonomous-research-ai-system) | Completed v0.2 standalone (`6e38260`) — Python SDK/CLI/FastAPI, 3 tests / 90.99% cov, benchmark PASS |

Their [full-project acceptance requirements](docs/planning/standalone-ai-projects.md) cover independently usable functionality, evaluation, security, recovery, operations and documentation. A skeleton or bounded CLI demo does not close these projects.

## Current development status

**83/83 components completed across v0.2 consolidated (01–80) and standalone project (81–83) scopes.** Components 01–80 passed v0.2 verification (`1,286` tests across all 80 folders on Python 3.12/3.13, plus `integration_platform.py`, `integration_market_maker.py`, and `integration_learned_components.py`), while Projects 81–83 are implemented as standalone SDK + CLI + FastAPI services with versioned SQLite persistence, RBAC, HMAC audit chains, frozen benchmarks, and `>=90%` test coverage on Python 3.12 & 3.13. Production live trading and hosted multi-node cloud deployment remain separate milestones.

Components [79 — RL-Based Market Maker](components/rl-based-market-maker/) and [80 — Deep Hedging for Options](components/deep-hedging-for-options/) now implement actual learned policies, causal inference, immutable selection/evaluation protocols, independent accounting/risk checks, replay/path interfaces and real compatible adapters. Their candidate-quality gates both **rejected** the recorded models; software capabilities and model promotion are tracked separately. [Release evidence](docs/verification/components79-80/REPORT.md) retains all failures as well as test results.

The original 78 suites retain 1,020 tests; 79/80 add 204 targeted tests (1,224 total). Both clean-source Python 3.12/3.13 matrices, all four GitHub CI jobs, actual component integrations and browser/accessibility checks passed. The 79/80 research-software release scopes are complete; both recorded candidate models remain unapproved. The catalog identifies implemented folders; the registry is authoritative for verified completion. [Migration evidence](docs/migrations/components-consolidation/REPORT.md) and [earlier hardening](docs/verification/all-component-hardening-2026-12-04/REPORT.md) remain historical.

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
