# Component 71 specification and decisions

## Acceptance scope

Strict captured-fact envelope/hash validation; configurable column types, required values, bounds, enums and safe simple patterns; business-key uniqueness; reference membership; event freshness/publication checks; explicit nonempty dataset gates; reason-only quarantine; and exact grouped decimal reconciliation.

Acceptance requires the functionality above to run independently, deterministic correctness/failure/restart tests to pass, at least 90% statement coverage, real installed-CLI smoke, lint/format checks, third-party advisory scan, package build and measured local performance. The predeclared small-workload budget is 5000 ms for the 500-record operation in scripts/benchmark.py; this is a regression budget, not a production SLO.

- Python API: `validate(records, rules, as_of=...)`, `reconcile(records, amount=..., group_by=[...], expected=[...])`.
- CLI: `validate --records records.json --rules rules.json --as-of UTC_TIME`; `reconcile --records records.json --rules totals.json`.
- Rules contain `columns` mapping names to `type` (`string`, `decimal`, `integer`, `boolean`, `timestamp`), `nullable`, optional `minimum`, `maximum`, `allowed`, and `pattern`. Simple patterns are restricted to one character class/quantifier and bounded input length; arbitrary executable or nested expressions are not accepted.
- Dataset options: `allow_extra`, `minimum_rows` (default 1), `unique_by`, `foreign_keys`, `max_age_seconds`, and `publication_after_event`. Freshness compares event time with explicit `as_of`; forecasts may explicitly disable the observed-fact publication ordering rule.
- All duplicate business-key rows are rejected, rather than silently choosing one. Quarantine contains row index, verified record ID where available and reason codes, not raw rejected payloads.
- The report separates row acceptance from the overall `passed` gate. Consumers must require a successful gate before publication. Empty input fails unless explicitly permitted.
- Reconciliation requires an explicit grain. If a `currency` field exists it must be in `group_by`. Missing, extra, duplicated or mismatched expected groups fail. Decimal strings/integers are exact; binary floats, nonfinite values, more than 38 significant digits or scales outside 18 places are rejected. Totals use an 80-digit local arithmetic context.
- Exit 0 means pass, 1 means a completed check with quality/reconciliation failures, and 2 means invalid input/configuration. Reports are JSON and can be saved as evidence.


## Captured-fact exchange contract v1

The public Python Record model is the inspectable schema. It requires schema_version=1, source, source_record_id, event_time, available_at, ingested_at, source_version, payload_sha256, payload and record_id. Timestamps normalize to fixed UTC microsecond strings. source_version identifies immutable raw capture bytes. payload_sha256 hashes deterministic compact/sorted ASCII JSON. record_id hashes source, source_record_id, event_time, available_at and payload_sha256; capture time/raw-snapshot version are provenance, not fact identity. Repeated facts preserve their first accepted envelope.

Money decimals are lexical strings. Float inputs are not silently converted into exact financial amounts by the quality gate. Hashes provide consistency, not external source authenticity. The contract is copied/versioned in each independent repository; the real integration test checks interoperability. It is an initial contract for components 68/71/70/72, not an imposed architecture for the remaining platform.

## Architecture and tradeoffs

This is a deterministic bounded local quality gate, not an automatic statement that data is true or licensed. Reference lists and expected totals must come from an independently justified source. Up to 50,000 input records and bounded JSON files are supported. Accepted output is plaintext and may contain source data. The component does not repair records, guess exchange rates, combine currencies, access external databases, or produce opaque quality scores.

The module boundaries and generated command help are the current contract. Defaults are local, bounded and independently runnable; no external paid service or real financial account is required. Component-level choices do not select a universal technology stack for the other components.

## Evidence and primary references

[Python Decimal documentation](https://docs.python.org/3/library/decimal.html) supports using exact base-10 arithmetic with explicit precision for reconciliation. High-precision test cases independently assert expected totals beyond the default arithmetic context.

Testing includes independent expected values/invariants, malformed data, boundary conditions, restart/retry behavior, actual filesystem/SQLite behavior where used, and meaningful failure injection. No results or performance claims are inferred from code alone.
