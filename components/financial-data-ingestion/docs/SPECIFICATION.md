# Component 68 specification and decisions

## Acceptance scope

Content-addressed immutable raw capture; CSV, NDJSON and UTF-8 document adapters; resumable transaction checkpoints; per-row quarantine; exact lexical JSON decimal preservation; stable fact identities; conditional HTTP capture with ETag/Last-Modified; bounded retry/backoff; and credential-free source handling.

Acceptance requires the functionality above to run independently, deterministic correctness/failure/restart tests to pass, at least 90% statement coverage, real installed-CLI smoke, lint/format checks, third-party advisory scan, package build and measured local performance. The predeclared small-workload budget is 5000 ms for the 500-record operation in scripts/benchmark.py; this is a regression budget, not a production SLO.

- Python API: `Ingestor(root)`, `ingest(config, bytes, batch_size=100, max_batches=None)`, `records`, `quarantine`, `fetch`.
- CLI: `ingest --config source.json --file data.ndjson` or `--url URL`; `records`; `quarantine`. Batch options can stop a run deliberately and resume it later.
- Set `INGESTION_ROOT`; default `.local/ingestion`. Raw blobs are named by SHA-256 and verified when reused. SQLite commits normalized rows, quarantine diagnostics and the snapshot cursor together.
- Source config requires `name`; format defaults to `ndjson`, with `id_field=id`, `event_field=event_time`, `available_field=available_at`. CSV uses the same named fields. Text requires explicit `event_time` and `available_at`; it records one document fact, not inferred financial facts.
- Structured records need a source ID and timezone-aware event/publication timestamps. Capture time is the actual ingestion clock. No historical availability is inferred from a file modification time.
- CSV cells remain strings; JSON decimal literals become their exact lexical strings rather than binary floats. Integer JSON values remain integers. Original bytes remain available in raw evidence.
- A malformed row is quarantined with a line number, reason code and raw hash; raw values are not echoed in diagnostics. A completed ingestion can contain quarantine: completion of capture is not a dataset quality pass.
- HTTP uses operator-chosen public credential-free URLs, conditional cache headers, three attempts for retryable HTTP/network failures and capped waits. Redirects and query/credential-bearing URLs are not supported in v0.1. Actual tests use only loopback servers.


## Captured-fact exchange contract v1

The public Python Record model is the inspectable schema. It requires schema_version=1, source, source_record_id, event_time, available_at, ingested_at, source_version, payload_sha256, payload and record_id. Timestamps normalize to fixed UTC microsecond strings. source_version identifies immutable raw capture bytes. payload_sha256 hashes deterministic compact/sorted ASCII JSON. record_id hashes source, source_record_id, event_time, available_at and payload_sha256; capture time/raw-snapshot version are provenance, not fact identity. Repeated facts preserve their first accepted envelope.

Money decimals are lexical strings. Float inputs are not silently converted into exact financial amounts by the quality gate. Hashes provide consistency, not external source authenticity. The contract is copied/versioned in each independent repository; the real integration test checks interoperability. It is an initial contract for components 68/71/70/72, not an imposed architecture for the remaining platform.

## Architecture and tradeoffs

Capture is limited to 10 MiB, 50,000 records per snapshot, 64 KiB per normalized fact and 1–1000 rows per transaction. Snapshot changes create a new immutable capture; replay of the same snapshot/mapping resumes its cursor. Stable fact IDs retain the original first-capture envelope when repeated in a later snapshot. No paid vendor adapter, PDF/OCR parser, credential store, distributed ingestion scheduler or streaming broker is included.

The module boundaries and generated command help are the current contract. Defaults are local, bounded and independently runnable; no external paid service or real financial account is required. Component-level choices do not select a universal technology stack for the other components.

## Evidence and primary references

[Python urllib.request](https://docs.python.org/3/library/urllib.request.html) documents HTTP request/header behavior. The implementation uses bounded reads, explicit no-redirect handling, and real HTTP failure/cache tests rather than claiming a vendor integration.

Testing includes independent expected values/invariants, malformed data, boundary conditions, restart/retry behavior, actual filesystem/SQLite behavior where used, and meaningful failure injection. No results or performance claims are inferred from code alone.
