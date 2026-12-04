# Macroeconomic Intelligence — local v0.1 contract

MACRO_ROOT selects private state. Ingest accepts immutable records with id, available_at and payload (series, period, value/null, unit, frequency M/Q/A, seasonal_adjustment SA/NSA, citation). Actual local capture is recorded; future-source timestamps fail. As-of takes known_at/series and selects the latest publication for each period only when both publication and capture are known. A late capture of an older release cannot replace a newer publication. Ambiguous simultaneous vintages and mixed unit/frequency/adjustment contracts fail. Optional sum/mean/last aggregation requires an exact unique expected_periods list, complete matching observations and nonnull values. The caller chooses economically appropriate stock/flow aggregation; no implicit seasonal adjustment, interpolation or frequency conversion occurs. Release records act as a supplied calendar, not an automatically fetched current schedule. FRED/ALFRED/provider ingestion and population-scale coverage are deferred.

## Common interface

`macroeconomic-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_macro.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Immutable journal contract

Ingest records carry id, available_at and payload. Canonical content hashes, private SQLite files, atomic batches and immutable IDs support exact duplicate replay and reject conflicting reuse. Queries require both source availability and actual local capture by known_at. Each journal record is capped at 64 KiB, batches at 1,000, and a known-query result at 10,000. Larger workloads fail rather than silently truncate. Permission/symlink changes and body corruption fail. The ledger is plaintext and the host owner can rewrite it; checksums are not signatures or external attestation. Replaying an input retains the first capture time. Snapshot/interpretation semantics remain component-specific.

## Research and rights

[Primary design reference](https://fred.stlouisfed.org/docs/api/fred/alfred.html) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
