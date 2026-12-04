# Prediction Accountability System — local v0.1 contract

ACCOUNTABILITY_ROOT selects private state. Register numeric/binary forecasts with id/entity/target_at/kind/value/lower/upper/citation. No caller registration timestamp is accepted. The target must be future; actual capture is stamped after the SQLite write lock is acquired and the target deadline checked there. Identical retries return the first registration, including concurrent identical writers; conflicting edits fail. Host/filesystem/clock owners remain trusted and this is not external timestamp notarization. Numeric intervals must contain the point; binary probabilities are in [0,1] and have no interval.

Outcome records require a known matured forecast, exact target observed_at, availability at/after observation and no future availability. Preserve outcome revisions immutably. Score at a real nonfuture known_at with explicit first/latest outcome-revision policy; publication and actual capture gates apply. Report pending, missing_outcome or scored, numeric absolute/squared errors, interval coverage and binary Brier score (p−y)^2. Ambiguous same-time outcomes fail. The SDK accepts an operator clock for deterministic simulations/tests; the CLI exposes no backdating clock. The actual CLI smoke/integration preregisters a short synthetic target, rejects a premature outcome, waits for maturity and scores it. No external outcome authenticity or predictive skill follows from these bookkeeping checks.

## Common interface

`prediction-accountability-system run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_accountability.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Immutable journal contract

Ingest records carry id, available_at and payload. Canonical content hashes, private SQLite files, atomic batches and immutable IDs support exact duplicate replay and reject conflicting reuse. Queries require both source availability and actual local capture by known_at. Each journal record is capped at 64 KiB, batches at 1,000, and a known-query result at 10,000. Larger workloads fail rather than silently truncate. Permission/symlink changes and body corruption fail. The ledger is plaintext and the host owner can rewrite it; checksums are not signatures or external attestation. Replaying an input retains the first capture time. Snapshot/interpretation semantics remain component-specific.

## Research and rights

[Primary design reference](https://www.weather.gov/media/owp/oh/rfcdev/docs/Glossary_Forecast_Verification_Metrics.pdf) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
