# Global News Intelligence — local v0.1 contract

NEWS_ROOT selects private state. Ingest accepts operator-normalized English stories: story_id, revision, URL, origin, published_at, headline, body and explicit entity IDs. As-of selects the latest known correction after publication/actual capture; entity filtering uses exact supplied IDs. Deduplication groups identical normalized bodies within one claimed origin, preserving every citation; different origins are not automatically independent in reality. Source URL normalization removes fragments and utm_ tracking fields; URLs are identifiers and are never fetched. Tags policy/conflict/earnings/supply use a small deterministic English keyword set, not a trained event classifier. Payloads remain quoted data, never execution instructions. Live worldwide crawling, RSS/Atom parsing, paywall access, entity extraction and multilingual coverage are deferred; acquisition in this release is bounded local JSON ingestion. No source corpus is redistributed.

## Common interface

`global-news-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_news.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Immutable journal contract

Ingest records carry id, available_at and payload. Canonical content hashes, private SQLite files, atomic batches and immutable IDs support exact duplicate replay and reject conflicting reuse. Queries require both source availability and actual local capture by known_at. Each journal record is capped at 64 KiB, batches at 1,000, and a known-query result at 10,000. Larger workloads fail rather than silently truncate. Permission/symlink changes and body corruption fail. The ledger is plaintext and the host owner can rewrite it; checksums are not signatures or external attestation. Replaying an input retains the first capture time. Snapshot/interpretation semantics remain component-specific.

## Research and rights

[Primary design reference](https://www.rfc-editor.org/info/rfc4287/) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
