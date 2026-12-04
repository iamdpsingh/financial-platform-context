# Real-Time Event Processing: local v0.1 contract

Events use a bounded CloudEvents structured subset: id, source URI, type, time, partitionkey and JSON data. Topics have immutable partitions and retained-log capacity. SHA-256 partitioning keeps per-key order; duplicate topic/source/id with identical content is idempotent, conflicting content fails atomically. Consumer cursors advance on a valid lease acknowledgement. Expired leases retry with bounded attempts; terminal failures enter the dead-letter ledger. A new consumer group replays retained events.

The built-in sum reducer reloads the original event, uses exact decimal arithmetic, and commits aggregate state and acknowledgement together. Immutable reducer configuration and per-partition event-time watermarks bound lateness. Closed windows are partition-local; they do not imply a global watermark. Invalid decimal input leaves the claim unacknowledged. External consumers have at-least-once effects and must implement sink idempotency.

CLI commands: topic, publish, capture, group, claim, ack, nack, reduce, inspect. EVENT_DATABASE selects the private SQLite path. Publish/capture accept JSON arrays via --file; ack/nack accept a saved claim receipt. SDK Broker exposes lease and retry configuration. CLI reduce takes a configuration object such as {"amount":"amount","keys":["currency"]}.

This release is a single-host retained SQLite log, with no Kafka protocol, distributed consensus, automatic retention/pruning or remote API. Capacity includes acknowledged events and deliberately applies backpressure. The local benchmark measures 500 durable reductions, not institutional throughput.

## Design reference

[Primary reference](https://github.com/cloudevents/spec/blob/v1.0.2/cloudevents/spec.md). This implementation uses only the subset described above; it does not claim full protocol or production-platform compliance.
