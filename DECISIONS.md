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

## Pending proposals

- P001: Review the engineering, security, and integration baselines in this repository as component work starts.
- P002: Choose a shared-context distribution mechanism for component repositories.
- P003: ROADMAP.md proposes seven build phases. Component 75 is the first implementation; component 76 follows component 75, followed by the seven-component batch recorded in D013. Validate each next component’s boundaries, dependencies, repository name, and plan before implementing it.

For future decisions, record status, date, rationale, evidence, alternatives, and affected component IDs. Do not promote a proposal to a confirmed decision without supporting user direction or an authorized implementation decision.
