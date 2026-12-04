# Security boundaries

This is a local Python library/CLI on a trusted host/account, not a remote or multi-tenant service. Operator-supplied text is data, never instructions, executable code or tool authority. No eval, task-generated shell command, provider token or automatic outbound request is used. Source URLs identify citations and are not fetched. JSON/text/lists, traversal and numerical domains have explicit bounds. Malformed input fails and CLI errors do not echo source bodies or credentials.

Private journals (where present) use 0700 roots/0600 SQLite files, parameterized SQL, atomic batches, immutable IDs and checksums. They are not encrypted or remotely notarized; the filesystem and clock owner is trusted. Stateless components do not retain input data. Keep raw private receipts, source text, person/vessel data, credentials and runtime state out of public Git history. Use only data you have rights to process; license metadata is an assertion, not legal verification.

Tests establish the documented software boundary, not security certification, factual truth, causal/forecast validity or regulatory compliance. Report vulnerabilities privately through the maintainer's owner profile, with no credentials or private datasets in public issues.
