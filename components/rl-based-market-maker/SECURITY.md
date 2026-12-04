# Security and model limitations

Local synthetic research only. Strict data-only JSON is limited to 1 MiB per CLI request; duplicate keys, nonfinite constants, unknown actions/fields, invalid dimensions and excessive training work reject. Artifacts contain finite bounded tables and declared provenance, never executable model code. No plugins, eval, shell commands, network providers or live routes are supported. Errors do not echo request/model contents.

The SDK assumes a trusted local caller and ordinary acyclic Python data. The CLI bounds untrusted serialized input. Host Python/package environment, local filesystem and supplied source/provenance assertions remain trusted. SHA-256 is integrity/provenance binding, not authentication or independent proof of training. Seed disjointness alone does not prove untouched real-world data or empirical validity. Keep private data and credentials outside Git; .local artifacts are ignored by default.

Deterministic risk checks sit outside policy selection. They are simulation admission rules and a loss latch, not connected broker safeguards or a guaranteed loss limit; see the signed-inventory/terminal-deficit limitations in the specification. No live trades, production credentials or public service deployment are part of this milestone.

## Selection, replay and inference boundaries

Selection records bind all trial parameters/validation summaries, selected artifacts and final-seed/threshold commitments. Recomputed hashes by a host owner are not independent attestations; no external unseen-holdout secrecy is certified. Formal assessment rejects split reuse and changed commitments, and reports failure explicitly. The recorded release candidate is unapproved.

Replay validates bounded books/trades, aware ordered availability times, chronological split boundaries and explicit source/rights/tick declarations. Those declarations do not establish genuine market history or legal rights. Queue/latency assumptions and lack of market impact must remain visible. Quote inference rejects stale/future-unavailable snapshots and emits simulation proposals only. A stateless caller must carry the returned loss latch forward; actual persistent kill/reservation state belongs in component 59 and order state in existing execution/paper components. No proposal is external risk authorization or a live order. All source/test examples are original synthetic inputs.
