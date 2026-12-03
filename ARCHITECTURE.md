# Architecture

## Confirmed boundaries

- One central context repository: `iamdpsingh/financial-platform-context`.
- One separate repository per component, using IDs 01–78 from MASTER_SCOPE.md.
- Component code belongs in its respective repository, with local checkouts alongside this repository in the parent workspace.
- Repository separation does not determine process, service, database, or deployment boundaries.

## Open design questions

Runtime topology, data ownership, synchronous versus asynchronous interfaces, event schemas, storage, identity, deployment environments, and dependency direction are undecided. Record researched proposals as decision records before treating them as constraints.

## Proposed design process

For the selected component, establish its requirements and boundaries, data sources and rights, upstream and downstream contracts, failure behavior, and validation criteria. Describe integration options and their tradeoffs before selecting a stack.

No dependency graph or architecture has yet been validated.

## Implemented component boundary — 75

Component 75 is a standalone local IAM/secret-access service in `iamdpsingh/security-and-access-management`. It has no dependency on another component repository for version 0.1. Its local security events are not the future component 76 audit system. The optional component 76 batch import has been verified against a temporary real component 75 HTTP server. Continuous export/delivery and telemetry to 77 remain pending. See that repository’s specification, architecture, and security limits; its stack does not constrain the remaining components.

## Implemented component boundary — 76

Component 76 is a standalone local library/JSON CLI in `iamdpsingh/audit-and-governance`, with no external component dependency for its core. It verifies a keyed record chain, reconstructs versioned lineage, records decision/research facts, and checks signed checkpoint prefixes. Its optional IAM importer consumes component 75 export records; a real HTTP-to-CLI test verifies mapping, duplicate retries, and credential exclusion. It does not provide hosted ingestion, remote writer authorization, managed key custody, or remote checkpoint retention.

## Verified local foundation workflow — components 68, 71, 70, 72, 77

68 captures immutable raw bytes and emits versioned captured facts; 71 enforces schema/time/uniqueness/referential checks and exact currency-grouped totals; 70 commits native Parquet objects behind immutable transactional manifests; 72 selects only revisions available by both publication and actual capture time. 77 provides persistent metrics, redacted logs, local trace context and durable failure/recovery alert delivery. The core components remain independently runnable without sibling runtime dependencies.

The optional real workflow uses installed CLIs rather than mocks: interrupted/resumed capture, quarantine, exact 0.30/0.60 USD totals, old snapshot reads, compaction, late-revision exclusion, real loopback webhooks and component 76 signed lineage. The existing real 75-to-76 import also runs. Component 72 CI pins all six sibling source revisions and repeats the workflow. Dataset sizes, local SQLite/Parquet limits, trust boundaries and unsupported production features are documented in each public component specification.
