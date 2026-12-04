# Local v0.1 acceptance gate

Implement the explicit contract in SPECIFICATION.md independently. Before completion, verify known expected values or annotated evidence; malformed/duplicate/missing/incompatible/boundary inputs; historical availability; deterministic replay/restarts where stateful; bounded parsing, citation fidelity and redacted errors. Synthetic annotations and scenarios do not establish financial predictive accuracy, causality or source truth.

Require locked Python 3.12/3.13 lint/format, ≥90% statement coverage, actual installed CLI smoke, dependency audit, and wheel/source builds. Local regression budget defined before measurement: 100 synthetic example operations under 10,000 ms (stateful examples use exact idempotent replay). Test real sibling integrations when available and distinguish fixtures. Record source SHA, commands, environment, observed results and limitations. No live trading or public service deployment is authorized by this build.
