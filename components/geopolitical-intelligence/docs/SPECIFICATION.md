# Geopolitical Intelligence — local v0.1 contract

GEOPOLITICAL_ROOT selects private immutable assertions. Each record has event_id, kind (conflict/election/sanction/diplomacy), occurred_at, countries, actors, assertion, stance (supports/disputes/uncertain), source_group and citation. Occurrence cannot follow disclosure. As-of groups assertions under an explicit event identity and preserves conflicting evidence; incompatible kind/time identities require operator resolution. A dispute yields disputed status, a supporting report yields reported, otherwise unresolved. Count distinct claimed supporting source groups without converting that count into probability or truth. Country filtering uses explicit IDs; no guessed actor resolution, culpability, aggressor, event severity or geopolitical/financial causal forecast is generated. This is not an ACLED adapter and no ACLED dataset is copied; its source-reported event approach is methodological context only.

## Common interface

`geopolitical-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_geopolitics.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Immutable journal contract

Ingest records carry id, available_at and payload. Canonical content hashes, private SQLite files, atomic batches and immutable IDs support exact duplicate replay and reject conflicting reuse. Queries require both source availability and actual local capture by known_at. Each journal record is capped at 64 KiB, batches at 1,000, and a known-query result at 10,000. Larger workloads fail rather than silently truncate. Permission/symlink changes and body corruption fail. The ledger is plaintext and the host owner can rewrite it; checksums are not signatures or external attestation. Replaying an input retains the first capture time. Snapshot/interpretation semantics remain component-specific.

## Research and rights

[Primary design reference](https://acleddata.com/methodology/acled-codebook) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
