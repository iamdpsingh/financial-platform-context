# Monetary Policy Intelligence — local v0.1 contract

POLICY_ROOT selects private immutable state. Ingest records carry bank, decision_id, revision, announced_at, effective_at, rate (decimal annual fraction), statement, excerpts and citation. Excerpts must be exact substrings of the supplied statement. Availability cannot precede announcement, and effective time cannot precede announcement within this scoped contract. As-of separates known_at from effective_at: already announced future decisions remain in a calendar and do not alter the active rate early. Select the latest known publication for each decision, retaining historical versions. Conflicting simultaneous revisions/effective-rate decisions fail; do not pick an arbitrary rate. This is an operator-normalized single-policy-rate history per bank, not a central-bank crawler, full multi-rate corridor model, policy recommendation or forecast. Timezone conversion is explicit through aware input timestamps.

## Common interface

`monetary-policy-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_policy.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Immutable journal contract

Ingest records carry id, available_at and payload. Canonical content hashes, private SQLite files, atomic batches and immutable IDs support exact duplicate replay and reject conflicting reuse. Queries require both source availability and actual local capture by known_at. Each journal record is capped at 64 KiB, batches at 1,000, and a known-query result at 10,000. Larger workloads fail rather than silently truncate. Permission/symlink changes and body corruption fail. The ledger is plaintext and the host owner can rewrite it; checksums are not signatures or external attestation. Replaying an input retains the first capture time. Snapshot/interpretation semantics remain component-specific.

## Research and rights

[Primary design reference](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
