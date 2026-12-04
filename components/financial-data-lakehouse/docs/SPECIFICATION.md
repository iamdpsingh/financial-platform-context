# Component 70 specification and decisions

## Acceptance scope

Native ZSTD Parquet objects, source/date partitions, transactional snapshot manifests, immutable version time travel, content-integrity checks, stable-fact deduplication, additive top-level payload schemas, compaction retaining old snapshots, and non-destructive orphan discovery.

Acceptance requires the functionality above to run independently, deterministic correctness/failure/restart tests to pass, at least 90% statement coverage, real installed-CLI smoke, lint/format checks, third-party advisory scan, package build and measured local performance. The predeclared small-workload budget is 5000 ms for the 500-record operation in scripts/benchmark.py; this is a regression budget, not a production SLO.

- Python API: `Lakehouse(root)`, `commit(dataset, records)`, `query(dataset, version=None, source=None, limit=1000)`, `snapshots`, `compact`, `orphans`.
- CLI: `append --dataset facts --file records.json`, `query --version 1`, `snapshots`, `compact`, `orphans`.
- Set `LAKEHOUSE_ROOT`; default `.local/lakehouse`. SQLite commits catalog versions atomically after immutable data objects have been written. An interrupted unpublished write may leave an orphan object; readers use committed manifests only.
- Parquet has native timestamp/identity columns, a JSON payload and the validated original envelope. Money remains exact lexical strings in JSON; this is not an inferred decimal analytics schema. DuckDB reads/writes the real Parquet files with bounded internal queries and no caller-supplied SQL.
- Objects are grouped by source/UTC event date and addressed by their byte digest. Each snapshot records file hashes, row counts, payload field kinds and operation. Reads verify file and manifest integrity first.
- New top-level payload keys are additive/optional. Incompatible kind changes fail; deeper semantic schema remains the responsibility of component 71. Repeated facts preserve the first accepted envelope.
- Compaction creates a new manifest and replacement objects without deleting files referenced by older snapshots. Historical reads remain valid. `orphans` lists unreferenced files and never deletes them.
- Initial scope caps a dataset and each query/compaction at 10,000 facts. DuckDB uses two threads and a 256 MiB memory setting. This is intended for bounded local validation, not institutional data volumes.


## Captured-fact exchange contract v1

The public Python Record model is the inspectable schema. It requires schema_version=1, source, source_record_id, event_time, available_at, ingested_at, source_version, payload_sha256, payload and record_id. Timestamps normalize to fixed UTC microsecond strings. source_version identifies immutable raw capture bytes. payload_sha256 hashes deterministic compact/sorted ASCII JSON. record_id hashes source, source_record_id, event_time, available_at and payload_sha256; capture time/raw-snapshot version are provenance, not fact identity. Repeated facts preserve their first accepted envelope.

Money decimals are lexical strings. Float inputs are not silently converted into exact financial amounts by the quality gate. Hashes provide consistency, not external source authenticity. The contract is copied/versioned in each independent repository; the real integration test checks interoperability. It is an initial contract for components 68/71/70/72, not an imposed architecture for the remaining platform.

## Architecture and tradeoffs

This is a local snapshot protocol, not Apache Iceberg/Delta compliance or distributed lakehouse storage. The catalog/host owner is trusted; digests detect accidental changes but are not signer authentication. Process-failure publication safety is tested, not arbitrary power-loss/filesystem guarantees. No S3, distributed writer coordination, destructive vacuum, external SQL execution or streaming broker is included.

The module boundaries and generated command help are the current contract. Defaults are local, bounded and independently runnable; no external paid service or real financial account is required. Component-level choices do not select a universal technology stack for the other components.

## Evidence and primary references

[DuckDB Parquet support](https://duckdb.org/docs/1.5/data/parquet/overview) and [COPY](https://duckdb.org/docs/1.5/sql/statements/copy) provide the native storage/query mechanisms. The tested lockfile selects DuckDB 1.5.6; only tested APIs are used.

Testing includes independent expected values/invariants, malformed data, boundary conditions, restart/retry behavior, actual filesystem/SQLite behavior where used, and meaningful failure injection. No results or performance claims are inferred from code alone.
