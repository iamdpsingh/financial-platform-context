# Full standalone AI project components — 81–83

Added by the user on 2026-12-04. Each entry is both a platform component and a full independently usable industrial project, with its own public MIT repository and Dhruv Pratap Singh attribution. Their separate public repositories now contain requirements and licensing; all three implementations are **not started**. Names, objectives, applications and the standalone/full-project requirement are confirmed; the detailed engineering breakdown below is a proposed planning baseline. Stack, model/provider choices, supported domains, datasets, budgets, topology and quantitative acceptance thresholds must be established before implementation.

| ID | Project/component | Primary objective | User-stated potential applications |
| --- | --- | --- | --- |
| 81 | Self-Improving AI Trading Agent | Discover, validate, optimise and adapt quantitative trading strategies | ArthaVenture, quantitative research, algorithmic trading, portfolio management |
| 82 | Advanced RAG System | Retrieve, contextualise and verify knowledge across multiple data sources | TRĀYAK, ArthaVenture, enterprise knowledge systems, financial intelligence |
| 83 | Autonomous Research AI System | Independently research, formulate hypotheses, conduct experiments and verify findings | Scientific research, financial research, cybersecurity, market intelligence, software engineering |

## Meaning of full standalone project completion

Each project needs its own supported product scope, usable end-to-end interfaces, installation and operation path, persistent state where applicable, documented contracts, examples and independent acceptance evidence. A library/CLI skeleton, canned demo, untrained model, thin orchestration wrapper, or the original components' bounded local v0.1 gates alone cannot establish full-project completion. Prototype milestones must remain explicitly partial.

Before calling a project complete, record the agreed product/release requirements and demonstrate every required capability. Include:

- Independently reproducible installation, pinned dependencies/configuration, usable user/admin and integration interfaces appropriate to the product, and end-to-end workflows using declared supported sources/models/tools. Record external service prerequisites and mock/synthetic limits.
- Versioned data/model/index/experiment state, migrations, idempotency/checkpoint/retry behavior, defined failure handling and tested recovery/backup/restore or rollback where applicable.
- Identity and resource permissions, secrets handling, isolation and least-privilege tool/data access, malicious input/prompt-injection handling, audit trails and model/provider/data licensing records.
- Independent functional, model-quality and adversarial evaluations, frozen versioned evaluation sets and baselines, explicit acceptance thresholds, regression suites, repeatable CI and real compatible integration tests. Passing software assertions alone is not an empirical-quality result.
- Measured latency/throughput/cost/resource limits under declared workloads, health/telemetry, failure and recovery drills, operational runbooks, release notes and a reproducible deployment path in an agreed test environment. Do not infer production readiness at an untested scale or topology.
- User/developer documentation, supported/deferred features, source/evidence-linked reports and the exact tested commit. Record the verified public repository URL and completion evidence centrally only when available.

A suitable user interface may be a web application, CLI, API/SDK, or combination selected from real user workflows. This scope update does not silently select a stack or authorize live trading, public service deployment, third-party messaging, production credentials or arbitrary external actions. Those remain separately scoped operational actions.

## 81 — Self-Improving AI Trading Agent

The standalone product must connect strategy discovery, explicit hypotheses, reproducible experiments, independent verification, selection/optimization, controlled adaptation, paper evaluation and monitored version/rollback workflows. Its improvement loop must generate and evaluate actual strategy/model changes against a fixed objective and reference baseline, with immutable experiment provenance and rejection of unqualified candidates.

Proposed acceptance includes causal/point-in-time inputs, training/validation/untouched evaluation splits, all selection trials, realistic transaction costs/latency/fills, multiple seeds and uncertainty, regime stress and model misspecification. Adaptive changes must pass independent risk/validation controls and remain observable/reversible. Test kill/rejection paths, holdout reuse, failed adaptations, restart/replay, provider outages and access/audit boundaries. Success is measured against predeclared criteria; neither autonomous research nor backtest gains prove future profitability.

Candidate reuse: 33–40 research capabilities, 67 experimentation, 59 independent risk, 48 paper trading and 65 incubation, with optional learned market-making/hedging strategies from 79/80 once built. These are planning candidates, not implemented integration claims. This product's research/adaptation loop is broader than a single quoting or options-hedging policy.

## 82 — Advanced RAG System

The standalone knowledge product must ingest supported source types; preserve provenance and versions; handle source updates/deletions; index and retrieve relevant evidence; rerank/contextualise it; produce source-linked answers; and evaluate claim support, conflicts, freshness and abstention. Specify supported modalities/languages, source connectors, access model and evaluation domains rather than implying universal document support.

Enforce permissions at retrieval and answer boundaries, including cross-user/collection isolation and cache handling. Evaluate retrieval quality, grounded answers, source/citation correctness, unanswerable/conflicting/stale questions and changes/deletions with a frozen annotated evaluation set. Test malicious documents/prompt injection, data exfiltration attempts, reindex/recovery, provider failures, quotas and declared load/cost/latency budgets. A citation indicates traceability and support to assess, not automatic factual truth.

Candidate reuse: 68 ingestion, 70/71/72 provenance/storage/quality/time-aware data, 73 serving and 75/76 IAM/audit where their contracts fit. The project still needs its own complete query/admin workflows and standalone deployment path; it cannot assume all existing contracts are compatible.

## 83 — Autonomous Research AI System

The standalone research product must turn a scoped question into a traceable research plan, source acquisition, explicit hypotheses, bounded experimental/tool execution, analysis, independent verification and reproducible evidence-linked findings. Include resumable research jobs, budgets/deadlines, permitted tools/capabilities, review checkpoints and reporting of uncertainty, negative results and limitations.

Test source authenticity/support, contradictory and circular evidence, fabricated citations/results, hypothesis-to-experiment traceability, reproducibility and evaluator independence. Verify execution isolation, filesystem/network/tool boundaries, cancellation, quota enforcement, failed/stalled tools or agents, checkpoint recovery and required review. Evaluate research quality and completion against independent tasks and rubrics rather than only generated text or successful orchestration. Support claims for scientific, financial, cybersecurity or software domains require corresponding implemented workflows and evaluation evidence; the listed applications are not blanket certifications.

Candidate reuse: 67 experiments, 74 orchestration, 75/76 IAM/audit and optional 82 retrieval once built. Define contracts between 81's trading-specific loop and 83's general research workflow instead of duplicating functionality or assuming an integration.

## Context, reuse and remaining work

ArthaVenture and TRĀYAK are the user's potential downstream application names. The existing platform name is unchanged. Development of those separate products, including TRĀYAK and separate financial-crime projects, remains outside this workspace; future reuse adapters need their own defined scope.

The [supplied quantitative ML/AI notes](../research/quantitative-ml-reference-2026-12-04.md) remain guidance for relevant future development. The following repositories are already recorded in the [master context references](../../MASTER_SCOPE.md#additional-source-repositories), and remain part of this context:

- [FinceptTerminal](https://github.com/Fincept-Corporation/FinceptTerminal)
- [Machine Learning for Trading](https://github.com/stefan-jansen/machine-learning-for-trading)
- [Awesome Quant](https://github.com/wilsonfreitas/awesome-quant)

Select appropriate techniques/examples during each project's design, validate their claims and compatibility, and check upstream terms before reuse. No upstream code is imported by this planning update.

Current count: **83 components; 80 completed documented local/research v0.1 scopes; 3 not started (81–83)**. Only these three full standalone projects remain not started. Components 79/80 have completed research-software releases with both saved model candidates explicitly rejected. All earlier 1,020-test suites and 78-component integration/CI evidence exclude the additions. Broader full-feature/production milestones for the existing components remain separate and are not closed by the local research releases.
