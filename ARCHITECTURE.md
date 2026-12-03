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
