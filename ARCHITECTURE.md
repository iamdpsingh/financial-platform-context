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
