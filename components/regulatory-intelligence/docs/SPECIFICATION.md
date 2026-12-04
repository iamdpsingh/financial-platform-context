# Regulatory Intelligence — local v0.1 contract

REGULATORY_ROOT selects private notices. Ingest includes rule_id, jurisdiction, revision, published_at, effective_at/null, proposed/adopted/withdrawn status, text and citation. An adopted notice requires an explicit effective timestamp. As-of selects latest known notice by publication, exposes unified text diffs between versions, and marks the supplied adopted status effective only at/before the requested effective_at. Withdrawal is a supplied notice state, not inferred legal repeal. Conflicting simultaneous versions fail. This is a local operator-normalized notice monitor; it does not download jurisdictions, interpret legal force, infer cross-document amendments or provide compliance advice. Verify legal status against the relevant official publication before legal reliance.

## Common interface

`regulatory-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_regulatory.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Immutable journal contract

Ingest records carry id, available_at and payload. Canonical content hashes, private SQLite files, atomic batches and immutable IDs support exact duplicate replay and reject conflicting reuse. Queries require both source availability and actual local capture by known_at. Each journal record is capped at 64 KiB, batches at 1,000, and a known-query result at 10,000. Larger workloads fail rather than silently truncate. Permission/symlink changes and body corruption fail. The ledger is plaintext and the host owner can rewrite it; checksums are not signatures or external attestation. Replaying an input retains the first capture time. Snapshot/interpretation semantics remain component-specific.

## Research and rights

[Primary design reference](https://www.federalregister.gov/developers/documentation/api/v1) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
