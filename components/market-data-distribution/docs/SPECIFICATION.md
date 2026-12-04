# Market Data Distribution — local v0.1 contract

FEED_ROOT selects retained state. Reset starts a new epoch at an explicit sequence with absolute level quantities. Publish requires the same epoch and exactly next sequence; quantity zero deletes a level. Duplicate command IDs return the original receipt, while ambiguous sequences/levels fail. Poll takes epoch, after_sequence and bounded limit; it returns a chunk and next cursor or resync_required with a snapshot if an epoch changed or the cursor predates retained history. Only the last 1,000 delta events are retained; slow readers must resynchronize. Future cursors fail, empty polls are heartbeats. This is a local JSON/SQLite feed and polling subscription contract, not a websocket/pubsub server, multicast transport or low-latency market-data claim.

## Common interface

`market-data-distribution run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_feed.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Durable local state

Mutations have unique command id and optional expected_revision. A single SQLite transaction checks current state, runs a trusted deterministic transition and writes state plus command receipt together. Identical commands return their original response even after later state changes; conflicting ID reuse or stale CAS fails. This is historical idempotency, not a fresh authorization decision. Failed transitions/size checks roll back. Snapshots checksum the state; private roots/files and symlink checks enforce a local filesystem boundary, not remote authentication or encryption. State is capped at 1 MiB, commands at 64 KiB, responses at 128 KiB and retained receipts at 100,000; no automatic pruning is implemented. Owner/venue identities are operator assertions. Use new roots for incompatible configurations.

## Evidence and rights

[Primary design reference](https://www.rfc-editor.org/info/rfc6455/) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
