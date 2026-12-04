# Security boundaries — version 0.1

This is a local audit library and CLI, not a production hosted audit service. Its public source license does not authorize deployment or publication of real audit data.

## Threat model

The keyed chain detects post-ingestion modification by a party that can alter the database but does not possess the original signer key. Record removal/reordering within the remaining chain is detectable. A trusted earlier checkpoint is required to detect removing a valid suffix or rolling back to an older database. The host, Python process, key custodian, local writer, and independently retained checkpoint are trusted.

Anyone possessing the signing key can forge records and checkpoints. A compromised host can lie about facts before signing. Imported actor identity is a claim from the producer; a checksum is not source authentication. This implementation does not verify that a claimed dataset digest matches an actual file or that a recorded approval was authorized.

## Data handling

- Keep parent directories 0700 and database/key files 0600. Never commit runtime files, real audit exports, keys, credentials, or production snapshots.
- Events are **plaintext at rest** apart from their authentication tags. HMAC provides integrity/authenticity within its key boundary, not encryption or confidentiality.
- Store only audit facts suitable for retention. Rationale is bounded free text and must not contain secrets or private content inappropriate for the store. Unknown credential fields are rejected; arbitrary text cannot be perfectly secret-detected.
- JSON output escapes control characters. Validation errors deliberately omit submitted values. The CLI writes no key material to stdout/stderr.
- Retain a trusted checkpoint outside the mutable ledger and separate key custody from record exports. Checkpoints generated from already modified data cannot restore lost historical guarantees.

## Limits and future work

No network listener, remote writer authentication, MFA/SSO, tenant RBAC, encryption at rest, secure memory erasure, managed signing key custody/rotation, remote anchoring, WORM retention, deletion/retention API, migration framework, multi-host operation, disaster-recovery automation, or regulatory certification is implemented. Filesystem/key access grants signing authority, not merely event submission authority.

The source importer detects gaps only among expected/imported sequence IDs. It cannot identify an action the producer never logged or source records never exported. Integrity errors fail closed; there is no automatic repair that silently removes or resigns damaged records.

Report findings privately through the owner's established private channel. Do not publish real credentials or private event data in an issue. The tests and demonstration scripts use only synthetic temporary data.
