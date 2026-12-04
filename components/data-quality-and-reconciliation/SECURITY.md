# Security and recovery boundaries

Version 0.1 is a local trusted-host component. Public source publication does not authorize public service deployment or publishing real financial data.

This is a deterministic bounded local quality gate, not an automatic statement that data is true or licensed. Reference lists and expected totals must come from an independently justified source. Up to 50,000 input records and bounded JSON files are supported. Accepted output is plaintext and may contain source data. The component does not repair records, guess exchange rates, combine currencies, access external databases, or produce opaque quality scores.

Keep local runtime paths private (0700 directories and 0600 database/key/object files where created). The host administrator, source/configuration operator and local filesystem are trusted. Digests are consistency checks, not access control or cryptographic provenance. Source data and outputs can be plaintext; do not submit production credentials, private datasets or sensitive content to the examples. Validation failures intentionally omit raw submitted values.

Use a consistent SQLite backup or stop writers before copying runtime state. Preserve immutable source/Parquet objects together with their catalog where applicable; restoring only the catalog may reference missing data. Validate known synthetic queries and integrity checks before resuming. Retry exact fact IDs/inputs rather than overwriting state after an ambiguous completion. No automatic destructive repair or retention cleanup is performed.

Real tests use temporary synthetic data and loopback HTTP only. Remote URLs are operator-controlled capabilities, not inputs accepted from a public user interface. There is no unauthenticated remote write API. No production security certification, disaster recovery guarantee or regulatory compliance is asserted.
