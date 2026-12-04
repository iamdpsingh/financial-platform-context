# Financial Knowledge Graph — local v0.1 contract

GRAPH_ROOT selects private snapshots. Ingest one id/available_at/payload snapshot containing explicit entities (id, kind, name, aliases) and evidence-qualified edges (id,source,target,relation,valid_from,valid_to,available_at,citation,stance). Types and relations are enumerated in engine.py; endpoints must resolve and intervals are [from,to). Query separates snapshot knowledge/capture from edge availability and effective validity. Unicode NFKC/casefold alias resolution returns all matches and flags ambiguity; it never invents a merged identity. Directed simple paths are bounded to depth six, 100 results and 10,000 explored states. Disputed edges remain labeled and are not asserted facts. Snapshot size is also subject to the journal's 64 KiB bound even though structural limits permit more entries. RDF/OWL reasoning, automatic entity matching, distributed graph databases and causal inference are deferred.

## Common interface

`financial-knowledge-graph run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_graph.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Immutable journal contract

Ingest records carry id, available_at and payload. Canonical content hashes, private SQLite files, atomic batches and immutable IDs support exact duplicate replay and reject conflicting reuse. Queries require both source availability and actual local capture by known_at. Each journal record is capped at 64 KiB, batches at 1,000, and a known-query result at 10,000. Larger workloads fail rather than silently truncate. Permission/symlink changes and body corruption fail. The ledger is plaintext and the host owner can rewrite it; checksums are not signatures or external attestation. Replaying an input retains the first capture time. Snapshot/interpretation semantics remain component-specific.

## Research and rights

[Primary design reference](https://www.w3.org/TR/prov-o/) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
