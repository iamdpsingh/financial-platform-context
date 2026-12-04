# Consolidated component 76

User-authorized repository consolidation supersedes earlier separate-repository placement and visibility instructions below. This project is independently runnable under `components/audit-and-governance` in financial-platform-context. Follow the root AGENTS.md and publication policy. Preserve the component-specific acceptance and security requirements. Legacy release evidence remains historical.

# Component 76 — Audit and Governance

This repository implements only component 76 of the financial platform. Shared context is maintained in the private sibling `../financial-platform-context/` repository. Read its master scope, registry, decisions, and publication policy along with this repository's specification, architecture, and SECURITY.md.

Keep this component repository public with its MIT LICENSE and Dhruv Pratap Singh owner/profile attribution. The central context repository must remain private. Never copy private planning content or credentials into public artifacts.

Use standard HMAC-SHA256 through Python's hmac module; do not invent cryptographic primitives. Preserve deterministic encoding and protocol domain separation. Validate the full chain and graph before returning records or appending, and keep batch writes atomic. Event identifiers are idempotency keys: identical retries are allowed; conflicting retries fail. Do not weaken the signed-checkpoint requirements or claim unanchored truncation detection.

Never log raw input validation errors, ledger keys, passwords, bearer tokens, or secret values. All tests and scripts use synthetic temporary data. Data files, keys, and integration checkouts must remain ignored by Git.

Run `uv sync --locked`, lint/format checks, `uv run pytest --cov=platform_audit --cov-fail-under=95`, real CLI smoke, the real component 75 importer integration, advisory scan, and package build for relevant changes. Record the tested revision, commands, results, and limitations. Update the private context registry and progress at completion. No production deployment is authorized by publishing source.
