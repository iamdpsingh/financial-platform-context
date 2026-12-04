# Component 76 specification — version 0.1

## Problem and scope

Keep traceable local records of actions, decisions, and research transformations. Detect post-ingestion record tampering within the stated key boundary, reconstruct versioned data provenance, and consume component 75's audit export without duplicating retries or silently skipping source IDs.

This is a local trusted-writer library/CLI. It is not an authenticated multi-user service, an immutable storage appliance, a compliance certification, a policy approval engine, or the future experimentation lab.

## Acceptance criteria

- Append an event batch atomically; identical event-ID retries return the original receipt and conflicting retries fail.
- Verify sequence, canonical schema, identifier, recorded timestamp, previous link, and HMAC for every returned/appended record.
- Detect edits, interior gaps, reordering, wrong keys/metadata, and deletion crossing an externally retained signed checkpoint.
- Reconstruct ancestors of an exact entity ID/version, reject cyclic provenance, conflicting content hashes, and duplicate producers of one entity version.
- Preserve decision facts, actor claims, reasons, correlation IDs, and optional code/entity hashes without overwriting earlier decisions.
- Reject unknown payload fields and invalid source imports without echoing sensitive input; bound CLI input and batch/query sizes.
- Pass automated tests with at least 95% statement coverage, lint/formatting, the installed CLI smoke, real component 75 integration, advisory scan, and package build.
- Meet predeclared local regression budgets: one batch of 1000 synthetic events under 5000 ms, and p95 of 20 full verifications of that ledger under 1000 ms. These are not production SLOs.

## Event contract

Schema version 1 requires: `event_id`, component ID 1–78, `kind` (`audit`, `lineage`, `decision`, `research`), `actor`, `action`, `resource`, and timezone-aware `occurred_at`. Outcome is `recorded` by default, or `success`, `failure`, `denied`, `throttled`.

Optional fields: `correlation_id`, `inputs`, `outputs`, decision state/rationale, `code_commit`, and `source_digest`. Unknown fields are forbidden. Identifiers are bounded ASCII strings without whitespace/control characters. Resource `*` is allowed for imported/global scope. Times normalize to UTC; a claimed occurrence time is not proof of when an external action happened.

Entity references require `id` and `version`, with optional lowercase SHA-256 hex digest. Identity is the pair, not an ambiguous concatenated string. Inputs/outputs are bounded to 20 each, unique within each list, and cannot reference the same entity version on both sides. A lineage event needs both inputs and outputs. Research events may introduce root outputs. A decision needs its state (`proposed`, `approved`, `rejected`, `superseded`) and a nonempty rationale. Decision history records facts; it does not enforce who may approve.

Rationale is explicitly bounded free text; it must not contain credentials or sensitive content unsuitable for the audit store. No system can reliably infer and redact every secret embedded in arbitrary text. Extra `password`, `token`, or request-body fields are rejected because they are not part of the contract.

## Record and checkpoint protocol

A record envelope stores `seq`, validated canonical event JSON, server `recorded_at`, `previous_hash`, and `record_hash`. HMAC-SHA256 authenticates the ledger ID, sequence, event ID, event, recorded timestamp, and previous hash, using domain `record-v1`. Genesis is 64 zero hex characters. Input encoding is sorted-key compact ASCII JSON, with NaN disallowed. This is a versioned protocol encoding, not RFC 8785 compliance.

A checkpoint authenticates schema version, ledger ID, record count, and head hash under the separate `checkpoint-v1` domain. Verification checks its signature and that the exact prefix exists in the current verified ledger. Legitimate later appends are allowed. Without a trusted previously retained checkpoint, a valid tail can be removed or an older complete database restored without detection. A checkpoint generated after a deletion cannot establish that the earlier records existed.

## Queries and lineage

Queries filter verified records by recorded sequence (`after`), component, kind, actor, resource, and correlation ID. Ordering is ingestion sequence, not claimed occurrence time. Pages are 1–1000 records. Store the last returned sequence to continue a filtered query; a full export must collect all pages.

Lineage returns the target version and its transitive ancestors, edge-producing event IDs, known content hashes, and an `external` marker for entities with no recorded producer. External markers mean missing provenance, not verified external origin. Entity content hashes are reported facts; this component does not fetch or hash actual datasets on the caller's behalf.

## Component 75 adapter

Input rows must contain exactly `id`, `occurred`, `actor`, `action`, `resource`, `outcome`. Source IDs must be positive, contiguous, and ordered. The ledger requires the first source ID to be 1 and rejects a gap after an existing imported prefix. Immutable event IDs are `iam75:<instance>:<id>`; that namespace is reserved from generic append.

The importer maps `allowed` to `success`, preserves `denied` and `throttled`, preserves action/resource, converts the epoch timestamp to UTC, maps a null actor to `unknown`, and stores SHA-256 of the complete deterministic source-row JSON. This digest detects a changed retry even if timestamp conversion loses sub-microsecond detail. It is not a source signature. Instance names must uniquely identify one source database lifetime. A source reset requires a new instance.

Missing-event detection is bounded: the system detects imported source sequence gaps, local interior gaps, and anchored prefix removal. It cannot detect source actions never logged, unavailable future source records, or an unanchored deleted tail. It does not automatically poll, authenticate to, or retain credentials for component 75.
