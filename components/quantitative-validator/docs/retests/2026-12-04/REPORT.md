# Component 38 hardening retest — 2026-12-04

Tested source: `7ece18cb849ca91515aae87d916804856a53a485`. Original released source used for failing regression reproduction: `9adb5e70f034fd21b12e71174b1e622f2d88a11d`. Later evidence-only commits preserve source/tests/scripts/dependencies.

One lock-admission timestamp now governs registration admission, stored provenance and returned receipts; evaluation uses its own single admission instant.

Python 3.12 and 3.13: **14 tests passed per version**, ≥90% statement coverage (3.12: 98.79%). Locked lint/format, actual CLI smoke, resolved dependency audits and source/wheel build passed; the declared benchmark passed on Python 3.12. The newly added regression cases were first observed failing against an isolated copy of the original tracked source, then passed after the fix. No live data/trading or public service deployment was used.

Raw [3.12 metadata](3.12/result.json), [3.12 tests](3.12/tests.stdout.txt), [3.13 metadata](3.13/result.json) and [3.13 tests](3.13/tests.stdout.txt). Sibling files retain stdout/stderr for every command, including audits/builds and declared local benchmark. Different Python versions have isolated virtual environments and coverage files; there is no shared coverage database. Statement coverage and synthetic tests do not certify financial validity, external source truth, remote security or perfection. Current GitHub CI and full all-component workflow results are recorded in the private context after successful final-commit verification.
