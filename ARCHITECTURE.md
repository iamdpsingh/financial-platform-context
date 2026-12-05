# Architecture

## Confirmed boundaries

- One central context repository: `iamdpsingh/financial-platform-context`.
- Components 01–80 live in `components/<slug>/` in this public consolidated repository. Each remains independently runnable with its own package/tests/contracts. Components 81–83 remain separate public full-project repositories. This user-authorized change supersedes the original repository layout.
- Canonical component code belongs in the folders above; the original 78 repositories are historical migration sources and are archived following successful migrated checks. Local legacy checkouts are retained under `../legacy-repositories/` after verification.
- Repository separation does not determine process, service, database, or deployment boundaries.

## Open design questions

Runtime topology, data ownership, synchronous versus asynchronous interfaces, event schemas, storage, identity, deployment environments, and dependency direction are undecided. Record researched proposals as decision records before treating them as constraints.

## Proposed design process

For the selected component, establish its requirements and boundaries, data sources and rights, upstream and downstream contracts, failure behavior, and validation criteria. Describe integration options and their tradeoffs before selecting a stack.

The full 83-component dependency graph remains unvalidated. Components 79/80 now have explicitly tested CLI/replay/pricing/risk/paper edges recorded in the current release; other edges remain unvalidated; existing all-component workflows still cover only original IDs 01–78. Only the local component boundaries and tested workflow edges documented below have been verified.

## Implemented component boundary — 75

Component 75 is a standalone local IAM/secret-access service in `iamdpsingh/security-and-access-management`. It has no dependency on another component repository for version 0.1. Its local security events are not the future component 76 audit system. The optional component 76 batch import has been verified against a temporary real component 75 HTTP server. Continuous export/delivery and telemetry to 77 remain pending. See that repository’s specification, architecture, and security limits; its stack does not constrain the remaining components.

## Implemented component boundary — 76

Component 76 is a standalone local library/JSON CLI in `iamdpsingh/audit-and-governance`, with no external component dependency for its core. It verifies a keyed record chain, reconstructs versioned lineage, records decision/research facts, and checks signed checkpoint prefixes. Its optional IAM importer consumes component 75 export records; a real HTTP-to-CLI test verifies mapping, duplicate retries, and credential exclusion. It does not provide hosted ingestion, remote writer authorization, managed key custody, or remote checkpoint retention.

## Verified local foundation workflow — components 68, 71, 70, 72, 77

68 captures immutable raw bytes and emits versioned captured facts; 71 enforces schema/time/uniqueness/referential checks and exact currency-grouped totals; 70 commits native Parquet objects behind immutable transactional manifests; 72 selects only revisions available by both publication and actual capture time. 77 provides persistent metrics, redacted logs, local trace context and durable failure/recovery alert delivery. The core components remain independently runnable without sibling runtime dependencies.

The optional real workflow uses installed CLIs rather than mocks: interrupted/resumed capture, quarantine, exact 0.30/0.60 USD totals, old snapshot reads, compaction, late-revision exclusion, real loopback webhooks and component 76 signed lineage. The existing real 75-to-76 import also runs. Component 72 CI pins all six sibling source revisions and repeats the workflow. Dataset sizes, local SQLite/Parquet limits, trust boundaries and unsupported production features are documented in each public component specification.

## Verified local event/model/agent extension — 69, 73, 74

69 wraps selected captured facts in a bounded CloudEvents structured subset and uses a retained partitioned log with fenced consumer leases. 73 serves content-verified safe JSON models over authenticated loopback HTTP, with immutable model/route/request provenance. 74 is an independently usable trusted-code DAG runtime; optional narrowly configured connectors call 73 and 69. Deterministic built-in agents do not constitute an LLM provider.

The tested edge is 68 → 71 → 70 → 72 → 69 → 74 → 73 → 74 → 69, plus 76 signed lineage and 77 telemetry. The prior real 75 → 76 import also runs. A stable workflow ID derived from the source event prevents duplicate DAG submission, while stable per-step operation keys coordinate 73 request receipts and 69 event deduplication. The integration deliberately redelivers the input after workflow completion but before acknowledgement and observes one inference and one output event. This proves that scenario with cooperating local sinks, not universal exactly-once external effects.

Component 74 CI pins the other nine public revisions and repeats the complete workflow. State remains single-host private SQLite/files; per-partition watermarks, cooperative inference deadlines, process termination limits, bearer-token authentication and fixed tool cost units are explicit local boundaries. Production identity integration, arbitrary-model quality evaluation, distributed brokers/schedulers and broader 78-component topology remain separate work. See the [latest verification](docs/verification/next-three-components/REPORT.md).

## Verified research/market extension — 17, 16, 18–22, 25–27

17 retains cited numeric XML facts with explicit periods/units/dimensions and disclosure/capture-time gates. An explicit tested adapter chooses compatible facts for 16's normalized statement contract. It retains source citations, computes historical free cash flow and feeds 22 only alongside separately declared forecast/rate/share assumptions. This is the verified 17 → 16 → 22 edge; no automatic taxonomy/forecast inference or financial validity is claimed. The new result envelope is local-analysis-v1, separate from captured-fact v1.

18 and 19 retain Form 4/13F source revisions independently; unit/completeness/mapping and conservative purchase/amendment assumptions are explicit. 20's cited speaker text feeds 21 only with operator-supplied time intervals in authorized PCM recordings. This edge validates text/speaker transfer and measurements, not automatic alignment or psychological classification. 25, 26 and 27 are independent calculators over supplied market/contract/schedule inputs and named action, roll and discount conventions.

Component 27's integration pins all other nineteen public repositories. It executes actual research CLIs and the existing ten-component foundation scenario. These are composable verified scenarios, not a claim that every research output already flows through 68–77 or a validated full-platform dependency graph. See [research batch evidence](docs/verification/research-ten-components/REPORT.md) for scopes, exact revisions and observed results.

## Verified intelligence extension — next twenty roadmap entries

The new scopes exchange local-analysis-v1 requests/results over independently installed CLIs. Source journals preserve actual capture and declared publication; stateless financial/scenario calculations require explicit normalized units and assumptions. These interfaces do not imply compatibility with captured-fact-v1 or a full production platform topology.

Verified adapters/scenarios include 10 → 14 → 66 (available vintages, baseline forecasts/nowcasts, actual-time synthetic preregistration/scoring), 11 → 28 (supplied effective rate to option pricing), 01 → 08 (cited story to explicitly annotated numeric evidence), 09 → 05 → 03 (asserted typed links, declared shares and hypothetical coefficients), 29 → 30 (normalized base returns to causal trailing rules), and the prior 20 → 31 (cited lexical score to weighted aggregation). 04 conservation and 12/13/15/02/06/07 contracts are separately exercised. These mechanics do not validate source truth, legal force, population coverage, causality or forecast skill.

Component 66 CI pins the other 39 public revisions, runs real installed CLIs and invokes component 27's previous twenty-component verification. Scope/evidence are in the [latest batch](docs/verification/intelligence-twenty-components/REPORT.md). Independent local v0.1 releases remain distinct from full master-scope feature completion, empirical validation and production deployment.

## Verified execution, portfolio and risk extension

Twenty independent local-analysis-v1 components extend the earlier forty. Actual adapters connect 42 → 41 → 44 (resting book, matching, OMS), 41/42 → 43 → 61/32 (sequenced depth, replay and microstructure), and 41/49 → 51 → 50/53/59/24 (fills/costs, average-cost ledger, reconciliation, exposures, risk and report). Component 59 reserves capacity before simulated submission and atomically settles fresh reported exposure against partial/full reservations. Component 56 checks supplied margin rules. Component 58 consumes supplied equity observations and hosts integration; 23 contributes deterministic cited role proposals. Components 47/64/54/52/57 exercise supplied backtest/scenario/optimization/attribution contracts.

Cost-to-ledger conversion explicitly asserts lossless integer ticks/USD cents. Cross-repository mirroring uses stable IDs and retry receipts; there is no shared distributed commit. Local private SQLite state trusts host/clock owners and upstream normalized assertions. Health/kill and challenge rules are simulation contracts, not connected broker safeguards. Component 58 CI pins 59 sibling revisions and recursively runs the previous forty-component verification using actual installed CLIs. See [batch evidence and release limits](docs/verification/execution-twenty-components/REPORT.md).

## Verified scenario, stress and systemic-risk extension — 62, 63, 55

These independent stateless local-analysis-v1 components accept bounded supplied JSON and decimal-string/integer values. Component 62 maps declared economic/geopolitical drivers into additive/relative, lagged factor deviations. An explicit same-date/same-unit adapter supplies those changes to 63's declared portfolio sensitivities and Taylor curvature, issuer write-downs and hypothetical liquidation capacity/costs. Component 63's book loss reaches 55 only under an explicit capital-buffer assumption with other liabilities fixed. Component 55 applies fixed-LGD losses once per directed creditor claim when a debtor defaults, using synchronous absorbing rounds so cycles terminate.

Declared source availability, unit/coverage assertions and model coefficients are trusted inputs. Missing exposures and unknown nodes fail closed; partial network coverage warns rather than inferring absent links. The verified synthetic chain is not a calibrated econometric/clearing model or real-world systemic-risk classification. Component 55 CI pins the other 62 public repositories and invokes the prior sixty-component workflow with actual installed CLIs. [Scope, adapters and observed evidence](docs/verification/stress-three-components/REPORT.md).

## Verified complete local research/paper/command-centre workflow — final fifteen

Actual adapters connect 33 → 34 → 35 → 36, with 67 pinned artifact/dataset experiments and 38 preregistered synthetic holdout evaluation. Component 37 independently checks the safe rule against actual supplied order/fill/cash traces. Their bound evidence reaches 39 versioned lifecycle and 65 research-to-paper gates; 40 coordinates capability/budget/fence-protected handoffs. No arbitrary strategy/worker code or LLM inference is included in these scoped components.

The simulation edge is 59 risk reservation → 45 prepared stable child → 48 delayed/partial broker fills → 44 OMS/51 portfolio → 50 reconciliation/37 independent audit, plus partial/full atomic reservation-to-exposure settlement within 59. Component 46's validated safe-artifact outbox uses an isolated 59/48 account and latched kill controls. Component 60 separately verifies seeded interacting participant mechanics and cash/fee/inventory conservation. These interfaces do not imply universal contract equivalence or cross-repo distributed transactions.

Component 78 consumes supplied authorized snapshots for all 78 original IDs. Real component 75 validates active identity on every loopback browser/API request; 78 filters component payloads/counts, marks stale/unavailable results, rejects revoked sessions and fails closed during IAM outage. Token-free access events export to actual 76 and its signed checkpoint. Desktop/mobile semantic/keyboard/axe/CSP checks passed. Snapshots summarize supplied observations, not automatic live service probes, and the UI exposes no live trading controls.

Component 78 CI pins all other 77 public revisions and runs actual installed CLIs, recursively including the previous 63-component scenarios. [Final batch scope/evidence](docs/verification/final-fifteen-components/REPORT.md) records source/evidence commits, successful CI, supported models and deferred full-feature/empirical/production milestones. This is all-component synthetic verification, not a validated universal production dependency graph or empirical proof of market/strategy realism.

## Verified all-component hardening — 2026-12-04

Component 39's snapshot `effective_active` represents current eligibility after rechecking fresh passed evidence; `state.active` preserves historical activation when evidence expires. Consumers deciding current eligibility must use `effective_active`. Newly failed evidence clears the historical active selection transactionally. Component 38 uses one lock-admission timestamp per transition. Components 45/48 retain short readable generated IDs and use deterministic bounded digest IDs for long parents/orders, keeping original references separate; actual 59/45/48/50 maximum-ID handoffs passed.

Component 78 now runs all 78 declared full repository gates on both Python 3.12/3.13 in isolated environments and coverage databases, in addition to existing integration/browser checks. [Current hardening evidence](docs/verification/all-component-hardening-2026-12-04/REPORT.md) records exact pinned sources, raw gate outputs, six regression cases and the scoped empirical/production limits.

## Planned learned-policy extensions — 79/80

The user added RL-Based Market Maker (79) under Trading and Exchange Infrastructure and Deep Hedging for Options (80) under Portfolio Management and Risk. Both now have completed documented research-software releases; the following candidate-reuse discussion records the original plan. Proposed boundaries keep learned quoting/hedging policy training and evaluation in their own repositories while reusing compatible simulator, replay, cost, risk, experimentation and model-serving contracts. Candidate edges in the registry require contract validation; existing 78-ID command-centre views, manifests, scripts and CI have not been expanded or represented as 80-component verification.

Algorithms, observation/action spaces, option/venue scope, simulation dynamics, data rights, objectives and evaluation thresholds remain design decisions. The supplied reference notes do not select PPO/SAC or another stack and do not establish an optimal technique or empirical trading skill.

## Planned standalone AI project components — 81–83

Each is an independently runnable full product and a reusable component with explicit APIs/SDKs or other suitable interfaces: strategy research/adaptation (81), multi-source RAG knowledge (82), and bounded autonomous research (83). [Project requirements](docs/planning/standalone-ai-projects.md) distinguish their core functions, shared operational acceptance and candidate reuse of existing components. They may share compatible libraries/contracts without becoming a monorepo or thin wrappers that omit their own product capability. No new dependency, deployed topology or integration is verified yet.

ArthaVenture and TRĀYAK in the supplied application list describe potential downstream consumers. They do not rename this platform or add implementation of those external products here; a future adapter requires an explicitly scoped task and validated contract.

## Consolidation and first learned-policy milestone — 2026-12-04

The user explicitly authorizes making this repository public, consolidating 01–80 here and archiving the 78 historical public repositories only after migration verification. Current folder paths and legacy source commits are recorded in components.json and the migration provenance record. Source/test hashes of the original 78 are preserved; location metadata and the copied component 78 verifier entry point are updated for the root catalog. Root CI runs independent suites with isolated coverage/environments, actual installed-CLI workflows and browser checks. Nested historical workflows do not trigger GitHub jobs.

Component 79 now has an actual tabular Q-learning synthetic quoting environment, frozen evaluation, baseline comparisons and a tested 79→59→48→50 contract adapter. That earlier milestone was in progress. The subsequent 79/80 release completes recorded selection, causal replay/inference, neural hedging, immutable rejection gates and actual compatible adapters; both saved candidates remain unapproved. Projects 81–83 still have planning repositories and are not implemented. Existing historical claims of a private context or separate 01–80 repositories describe the earlier layout only.

## Verified learned-component research release — 79/80

All 80 implemented-folder gates pass on Python 3.12/3.13. New actual edges are 61→79 recorded-event replay, 79 quote inference with 59/48/50 paper/risk/reconciliation, and 80 neural hedge inference/28 price reference with 59/48/50 under an explicit centi-share adapter. Each component remains independently packaged with strict data-only interfaces and source/protocol hashes. These are tested contracts, not a validated universal 83-component dependency graph or industrial deployment. The original command-centre browser still has its previously scoped snapshot behavior; no new 80-ID control UI is asserted.

Both release candidates fail their frozen benchmark-improvement gates; component software completion is not model promotion. See docs/verification/components79-80/REPORT.md for exact source, raw matrices, full outcomes and empirical/production limits.

## v0.2 Advanced Platform Architecture (Phases 0–5 implemented — 2026-12-05)

Per [D060](DECISIONS.md) and [the v0.2 upgrade plan](docs/planning/v02-advanced-platform-plan.md), components across all core platform layers have been upgraded beyond v0.1 local/tabular baselines while maintaining backwards compatibility with `captured-fact-v1` and `local-analysis-v1`:

- **Live-ready connector layer (`connector-source-v2`):** Ingestion (`68`), streaming (`69`), filings (`17`), news (`01`), and market/macro loaders (`25`–`28`) support HTTP/WebSocket connectors with host allowlists, rate limiting, cursor/ETag checkpoints, Component 75 secret aliases, and deterministic offline replay cassettes for reproducible testing.
- **Analytical Lakehouse & PIT Feature Store (`70`, `71`, `72`):** Partitioned Parquet (`pyarrow`/`polars`) + `duckdb` SQL/feature queries enforcing strict publication-and-capture point-in-time boundaries and multi-source reconciliation.
- **Model & Quantitative Layer (`finplatform-model-v2`):** Upgrades domain engines (`01`–`32`), quant research (`33`–`40`, `67`), model serving (`73`), portfolio/risk/execution (`41`–`66`), and learned policies (`79`, `80`) to modern econometric, NLP, GBDT, convex optimization, and PyTorch/ONNX stacks with artifact SHA-256 verification and drift/calibration tracking.

## Supplemental market-data application boundary

Eight separately installed applications (`MDP-01`–`MDP-08`) export versioned read-only research outputs through the [scoped contracts](docs/planning/standalone-market-data-projects.md). The actual central consumer checks source pins, source-file integrity, payload/policy/result hashes, repetition and principal/temporal denials before constructing a synthetic research bundle. This is an initial tested transport/evidence boundary, not equivalence to local-analysis-v1 or proof of all domain edges. Private databases and execution/risk authority remain separate; original source ownership is preserved.
