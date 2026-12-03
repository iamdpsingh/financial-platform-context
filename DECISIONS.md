# Decisions

## Confirmed — 2026-12-03

- D001: Preserve the supplied list of 78 component IDs, names, functionality, nine domains, and inspiration.
- D002: Use the existing `Fintech - Components/` folder as the workspace for separate component repositories.
- D003: Each component will have its own repository.
- D004: Store shared scope, architecture, standards, dependencies, decisions, and progress in `https://github.com/iamdpsingh/financial-platform-context.git`.
- D005: Retain only the component list and inspiration from the pasted master document; its other prose does not establish additional instructions or architecture decisions.

- D006: The `Fintech - Components/` workspace is strictly for developing and testing the 78 listed components. Unrelated work must stay outside this folder.

- D007: Maintain a from-scratch build-and-test list covering all 78 components, as requested by the user.

- D008: Save each completed component’s verified repository link in the central component registry, together with its tested revision, completion date, and test evidence.

- D009: Begin sequential component implementation with 75 (Security and Access Management). Its first release uses a standalone local Python/FastAPI/SQLite service with Argon2id passwords, opaque revocable sessions, scoped role grants, and Fernet-encrypted secrets. These are component-specific implementation choices, not a platform-wide stack decision.

- D010 (visibility superseded by D011): Previously publish all 78 component repositories and the central context repository publicly. Apply the MIT License and Dhruv Pratap Singh owner attribution with verified GitHub, LinkedIn, and portfolio links. See PUBLICATION_POLICY.md.

- D011: Keep `financial-platform-context` private and all 78 component repositories public. This supersedes D010’s visibility choice for the central repository; MIT licensing and owner attribution remain in effect. Retest component 75 before proceeding to component 76.

- D012: After the requested component 75 retest passed, implement component 76 as an independently runnable local audit/lineage/decision ledger with strict facts, atomic SQLite batches, HMAC-SHA256 record chaining, signed checkpoints, and an optional component 75 export importer. The signer/host is trusted, event storage is plaintext, and an independently retained checkpoint is required for suffix/rollback detection. No production audit service or regulatory certification is claimed.

- D013: Fulfill the requested seven-component batch as seven completed in total (75, 76, 77, 68, 71, 70, 72), as stated before work began. Add five independently implemented/tested public repositories and rerun 75/76 regression checks.
- D014: Components 68/71/70/72 exchange captured-fact contract v1 with stable fact identities, raw-source and payload hashes, lexical monetary decimals, separate event/publication/capture times and conservative knowledge gating. This is a component-level tested contract, not an architecture mandate for all 78 components.
- D015: The local data workflow now includes resume/quarantine/quality/reconciliation, immutable Parquet snapshots, point-in-time revisions, real observability failure/recovery webhooks, signed audit lineage and real IAM-to-audit import. Its pinned CI test passed; production deployment, distributed storage/services and broader integrations remain separate work.

- D016: Fulfill the requested next three components in roadmap order: 69, 73 and 74, in separate public MIT repositories. Complete documented local v0.1 scopes, verify actual CLI/HTTP behavior and record evidence before completion. Source implementations and contracts are component-level choices, not a mandated platform stack.
- D017: 69 uses retained SQLite events, fenced at-least-once delivery, independent group replay and exact decimal reducer state committed atomically with acknowledgement. 73 accepts bounded safe JSON linear/logistic artifacts and persists immutable content hashes, route revisions and request receipts; it does not load arbitrary model code. 74 snapshots trusted tool capabilities, runs bounded durable DAGs with persistent cost units and uses stable operation keys plus workflow IDs for cooperating sink deduplication. Trusted subprocesses are not a security sandbox. These boundaries are documented and tested.
- D018: The actual ten-component workflow has passed locally and in pinned CI, including fitted synthetic inference, worker restart, deliberate source redelivery, one result publication, signed lineage and telemetry. Models are synthetic correctness fixtures, not evidence of financial predictive quality. Central context remains private; all ten completed component repositories are public with verified MIT attribution. Next proposed roadmap component is 17; it is not started.

- D019: The user's next-ten request is fulfilled in roadmap order with 17, 16, 18, 19, 20, 21, 22, 25, 26 and 27 as separate public MIT local v0.1 releases. A repeated request while work was active continued the same batch, not another ten. Each component has an explicit specification/acceptance gate and evidence; original IDs/names are preserved.
- D020: Components 17/18/19 use independently runnable private immutable disclosure ledgers with actual capture timestamps, explicit source metadata, idempotent accessions, unbranched replacement/addition policies and conservative as-of visibility. Cited 17 facts are explicitly mapped into 16; historical cash flow can seed 22 only with explicit forecast/share assumptions. These are local choices, not new mandates for all components or equivalence to captured-fact contract v1.
- D021: 16/22 implement exact-decimal, auditable historical/valuation math. 25/26 require supplied raw observations and explicit calendar/action/roll/unit conventions. 27 implements regular plain fixed-rate bonds with explicit schedules/day counts, binary64 pricing/risk and log-space yield bracketing. Their tests verify calculations and error boundaries, not live feed completeness, predictive performance or production suitability. 17's NSE/BSE/full-document coverage remains deferred.
- D022: 20/21 return cited deterministic English lexical evidence and explicitly aligned PCM measurements. The small original lexicon and synthetic audio validate software measurements only; no general sentiment accuracy or human stress/deception/return classifier is established. Automatic forced alignment is not implemented. This narrow exploratory scope honors the source component's uncertainty about stress indicators.
- D023: All ten new component Python 3.12/3.13 CI checks and the pinned twenty-component integration passed. The new batch has 126 tests; recorded completed suites total 463. Every new repository is verified PUBLIC/MIT with owner/profile attribution; shared context remains PRIVATE. Next proposed roadmap entry is 28, not started.

- D024: Fulfill the next-twenty request in roadmap order: 28, 12, 10, 11, 13, 15, 01, 02, 06, 07, 08, 09, 05, 03, 04, 14, 29, 30, 31, 66. Each is a separate public MIT local v0.1 release with preserved source identity, explicit acceptance scope and actual evidence. Local release completion does not close broader master-scope feature or empirical validity gaps.
- D025: This batch accepts bounded operator-supplied normalized JSON/CSV, explicit source/rights/entity/annotation assertions and named financial/statistical/scenario conventions. Seven components retain immutable private SQLite journals with actual capture gates; others are deterministic stateless calculations. These are component-specific choices and local-analysis-v1 contracts, not a new universal platform stack or captured-fact-v1 equivalence.
- D026: Corroborated news is not truth; geopolitical/regulatory assertions remain sourced, disputed/ambiguous evidence stays visible, and graph/supply/impact paths do not establish causal effects. Forecast/regime/sentiment tests verify synthetic numerical, temporal and evidence invariants without inventing real-world model skill. Live acquisition/OCR/semantic inference/vendor integrations remain deferred per specification.
- D027: Component 66 admits forecast registration before target time under its actual local clock after write-lock acquisition, preserves immutable versions/idempotent retries, rejects premature outcomes and scores explicit first/latest matured outcome revisions. The CLI offers no backdating clock; SDK test clocks are trusted simulations. Host/clock owners remain trusted and no external notarization or outcome authentication is claimed.
- D028: All twenty new Python 3.12/3.13 CI matrices and the pinned forty-component integration passed. The batch adds 194 tests; recorded completed suites total 657. All twenty new repositories are PUBLIC/MIT with owner/profile attribution; shared context remains PRIVATE. Next proposed roadmap component is 23, not started.

## Pending proposals

- P001: Review the engineering, security, and integration baselines in this repository as component work starts.
- P002: Choose a shared-context distribution mechanism for component repositories.
- P003: ROADMAP.md proposes seven build phases. Component 75 is the first implementation; component 76 follows component 75, followed by the seven-component batch recorded in D013. Validate each next component’s boundaries, dependencies, repository name, and plan before implementing it.

For future decisions, record status, date, rationale, evidence, alternatives, and affected component IDs. Do not promote a proposal to a confirmed decision without supporting user direction or an authorized implementation decision.
