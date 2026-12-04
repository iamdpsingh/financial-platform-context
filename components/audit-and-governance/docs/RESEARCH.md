# Research and decisions

Reviewed 2026-12-03; applies only to component 76's initial local scope.

| Primary source | Finding used | Decision |
| --- | --- | --- |
| [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) | Audit design should retain useful attribution while excluding credentials and treating event input as untrusted | Strict bounded facts, no raw request-body field, redacted errors, and explicit credential-exclusion tests |
| [Python hmac documentation](https://docs.python.org/3/library/hmac.html) | Standard keyed message authentication and constant-time digest comparison | Use HMAC-SHA256 and compare_digest with separate record/checkpoint/metadata domains |
| [SQLite transactions](https://www.sqlite.org/lang_transaction.html) | Snapshot reads and a single writer with explicit transaction control | Verify and append atomically under BEGIN IMMEDIATE; make read results snapshot-consistent |
| [W3C PROV overview](https://www.w3.org/TR/prov-overview/) | Provenance connects entities, activities, and agents | Model versioned entity inputs/outputs, action events, actor claims, and research correlation |

An unkeyed hash chain detects accidental damage but a database writer could recompute it. A keyed chain narrows forgery to the trusted signer/key boundary. It still cannot detect truncating a valid tail without a trusted external anchor. Signed checkpoints and explicit verification limits were selected instead of claiming immutable or tamper-proof storage.

A managed append-only/WORM store and externally anchored transparency log are stronger production options, with additional operational and trust assumptions. This local version does not impersonate those controls. A separate ingestion service with scoped authorization can be designed when needed; the CLI keeps the first component independently testable without adding another identity protocol.

The source adapter is intentionally strict about component 75's exported schema and IDs. It preserves a complete source-row digest without storing raw secret payloads. It does not turn a source-reported actor into an independently verified identity. The real integration test provides evidence that the current two implementations interoperate.

No paid data, cloud account, model endpoint, or external financial source is required. The HMAC primitive is supplied by Python's standard library; application chaining and checkpoint encoding are versioned protocol logic with an explicit trusted-key threat model.
