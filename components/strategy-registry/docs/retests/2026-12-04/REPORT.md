# Component 39 hardening retest — 2026-12-04

Tested source: `0232c0d7dd1971f40d338fa5c1df55ec32c9b8f8`. Original released source used for failing regression reproduction: `f994381a0c9529df1ebf08a89d2e90cfdf841a72`. Later evidence-only commits preserve source/tests/scripts/dependencies.

Activation rechecks all latest fresh passing gates. New ineligible evidence clears the active selection. Snapshots expose current effective_active separately from historical state.active, so time expiry is visible without rewriting history.

Python 3.12 and 3.13: **13 tests passed per version**, ≥90% statement coverage (3.12: 99.42%). Locked lint/format, actual CLI smoke, resolved dependency audits and source/wheel build passed; the declared benchmark passed on Python 3.12. The newly added regression cases were first observed failing against an isolated copy of the original tracked source, then passed after the fix. No live data/trading or public service deployment was used.

Raw [3.12 metadata](3.12/result.json), [3.12 tests](3.12/tests.stdout.txt), [3.13 metadata](3.13/result.json) and [3.13 tests](3.13/tests.stdout.txt). Sibling files retain stdout/stderr for every command, including audits/builds and declared local benchmark. Different Python versions have isolated virtual environments and coverage files; there is no shared coverage database. Statement coverage and synthetic tests do not certify financial validity, external source truth, remote security or perfection. Current GitHub CI and full all-component workflow results are recorded in the private context after successful final-commit verification.
