# Acceptance gate

Scope: the bounded local v0.1 contract in SPECIFICATION.md, not the entire future platform component. Define observable independent expected values in tests and actual CLI smoke before recording completion.

1. Known annotated/synthetic examples yield the documented values, citations and units.
2. Malformed, duplicate, incompatible, missing and boundary inputs fail or return explicit unavailable reasons according to the contract.
3. Source-ledger components preserve immutable idempotent capture, amendments, restart and knowledge-time isolation; stateless components reproduce identical configured results.
4. No input text becomes executable instructions; bounded parsing and redacted CLI errors are verified. Local private disclosure files are checked for symlink/permission changes and corruption.
5. Locked Python 3.12/3.13 CI passes lint/format, ≥90% statement coverage, actual CLI smoke, dependency audit and packaging.
6. Local regression workload: 100 synthetic example operations, under 10,000 ms. Disclosure benchmarks intentionally measure idempotent durable re-ingestion; this is not a market throughput claim.
7. Real integration replaces sibling connector mocks where both sides exist. Synthetic financial/audio correctness is reported separately from model/market validity. No financial or stress label accuracy threshold is invented without labeled data.

Record exact source, commands, results and limitations in TEST_REPORT.md. Only recorded evidence closes the gate.
