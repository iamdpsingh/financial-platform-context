# Architecture and recovery

`models.py` defines strict facts and deterministic encoding. `ledger.py` owns private local storage, transactions, HMAC protocol checks, checkpoint verification, and lineage reconstruction. `iam.py` maps component 75 source rows. `cli.py` provides a bounded JSON stdin/file interface and redacted errors.

SQLite contains metadata and event envelopes. A separate 32-byte random HMAC key is created once with exclusive private-file creation. The metadata authenticates the ledger identity and schema under a separate HMAC domain. Initialization refuses existing paths or a shared key/database path; opening never generates a replacement key or schema.

Every mutation uses `BEGIN IMMEDIATE`, verifies the complete ledger and graph, stages the whole batch, validates the resulting graph, and commits atomically. Verification and queries use consistent read snapshots. Read paths also verify the entire ledger, so corrupted query metadata cannot silently filter out records. Event IDs and their canonical payloads establish idempotent retry behavior. A network producer would need an adapter and explicit authorization design; none is implied here.

The implementation deliberately favors inspectability over scale. Full-chain/graph checks are O(n) per request in stored facts and graph size, and repeated single-event appends can become quadratic over ledger growth. SQLite serializes writers with a ten-second lock timeout. No unlimited-volume, multi-host, or latency guarantee is made.

## Recovery procedure

1. Stop writers before a simple file-copy backup, or use SQLite's consistent backup facilities.
2. Preserve the database, original HMAC key, and a trusted independently retained signed checkpoint. Keep key custody separate from exported events and checkpoints.
3. Restore the original files into private directories with private permissions. Never initialize a new key over an existing ledger.
4. Run `platform-audit verify --checkpoint <trusted-file>`. Fail closed if verification fails. Run a query and lineage check for known synthetic/expected records before resuming writes.
5. Retry an ambiguously completed append using the exact original event IDs and payloads. Conflicting payloads require investigation, not an overwrite.

Loss of the original key prevents verification. Possession of the key allows forgery; no cryptographic mechanism here protects against a compromised signer. Restoring an older database without a retained checkpoint cannot prove its freshness. Checkpoint retention off the mutable ledger is an operator responsibility, not an implemented remote service.

## Integration boundaries

The core is independently runnable. Component 75 is an optional event producer, not an import-time or always-on runtime dependency. `scripts/integrate_iam.py` uses a temporary real IAM instance and exported HTTP security events, then calls this component's actual CLI. No production account or persistent runtime files are used. CI pins the component 75 source revision for reproducibility.

Component 77 telemetry, remote audit ingestion, managed/off-host checkpoint storage, retention policies, key rotation, schema migrations, RBAC, and full PROV interoperability remain future design/integration work. The entity/activity/actor ideas are inspired by PROV; no claim of W3C serialization or constraint compliance is made.
