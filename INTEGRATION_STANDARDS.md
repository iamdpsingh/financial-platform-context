# Integration Standards

## Confirmed

Components 01–80 live under components/<slug>/ in this public consolidated repository. Projects 81–83 live in separate public repositories. Tests use canonical folder paths; legacy repository links and pinned source records remain historical evidence.

## Proposed baseline

- Record producer, consumer, schema, versioning, and compatibility rules for each interface.
- Document identifiers, currencies, units, time zones, timestamps, and information-availability times for financial data.
- Define retry, idempotency, ordering, error, and recovery behavior where applicable.
- Validate contracts before connecting independently developed components.
- Track confirmed dependencies in COMPONENT_REGISTRY.md with evidence in decision records.

## Context distribution — undecided

Options include a pinned Git submodule, versioned snapshots, or explicit access to a sibling checkout. The shared conversation suggested a submodule; it has not been selected by the user. Do not install submodules or propagate context into component repositories automatically.

A component's own AGENTS.md should point to the chosen accessible context location and identify the component ID. Record the shared context revision used for consequential design decisions.

No API, event transport, schema format, shared SDK, or integration protocol has been selected globally; however, components adopting v0.2 upgrades follow the additive `connector-source-v2` and `finplatform-model-v2` contracts documented in [the v0.2 platform plan](docs/planning/v02-advanced-platform-plan.md), preserving backwards compatibility with `captured-fact-v1` and `local-analysis-v1`.
