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

## Pending proposals

- P001: Review the engineering, security, and integration baselines in this repository as component work starts.
- P002: Choose a shared-context distribution mechanism for component repositories.
- P003: ROADMAP.md proposes seven build phases. Component 75 is the first implementation; component 76 follows component 75, with component 77 next after its release. Validate each next component’s boundaries, dependencies, repository name, and plan before implementing it.

For future decisions, record status, date, rationale, evidence, alternatives, and affected component IDs. Do not promote a proposal to a confirmed decision without supporting user direction or an authorized implementation decision.
