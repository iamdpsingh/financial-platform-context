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

Component 75 is a standalone local IAM/secret-access service in `iamdpsingh/security-and-access-management`. It has no dependency on another component repository for version 0.1. Its local security events are not the future component 76 audit system. Export to 76 and telemetry to 77 remain pending integrations. See that repository’s specification, architecture, and security limits; its stack does not constrain the remaining components.
