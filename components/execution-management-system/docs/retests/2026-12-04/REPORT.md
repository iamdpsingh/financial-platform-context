# Component 45 hardening retest — 2026-12-04

Tested source: `e2822dcd379c45197f61d28bcfd7790c3bad4e04`. Original released source used for failing regression reproduction: `5ee3ca25aa28d7d34a81aa2440242ad2be4d8e2d`. Later evidence-only commits preserve source/tests/scripts/dependencies.

Derived child IDs preserve readable parent:index values while they fit; maximum-length parents use a deterministic SHA-256 fallback. Creation exposes first_child_id for bound approval adapters.

Python 3.12 and 3.13: **9 tests passed per version**, ≥90% statement coverage (3.12: 99.62%). Locked lint/format, actual CLI smoke, resolved dependency audits and source/wheel build passed; the declared benchmark passed on Python 3.12. The newly added regression cases were first observed failing against an isolated copy of the original tracked source, then passed after the fix. No live data/trading or public service deployment was used.

Raw [3.12 metadata](3.12/result.json), [3.12 tests](3.12/tests.stdout.txt), [3.13 metadata](3.13/result.json) and [3.13 tests](3.13/tests.stdout.txt). Sibling files retain stdout/stderr for every command, including audits/builds and declared local benchmark. Different Python versions have isolated virtual environments and coverage files; there is no shared coverage database. Statement coverage and synthetic tests do not certify financial validity, external source truth, remote security or perfection. Current GitHub CI and full all-component workflow results are recorded in the private context after successful final-commit verification.
