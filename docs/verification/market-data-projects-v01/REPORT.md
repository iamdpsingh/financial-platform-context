# Eight standalone market-data research cores - verification

Date: 2026-12-05, Asia/Kolkata. Central base: `9606f8652102cf706b12ec5667fd9267082763e0` on a clean tree before this work. New central source was tested as a worktree; [consumer source hashes](consumer-source-hashes.json) identify the implementation independently of this later evidence packet. Original 01-83 code, historical evidence and source mappings were not changed.

## Observed outcome

Eight separate local Git repos now contain independently installable first-release offline research cores, strict schemas/policy/time/integrity checks, exact monetary calculations, versioned outputs, synthetic fixtures, reports, tests, uv locks, MIT/owner attribution and CI definitions. Full advanced projects remain IN PROGRESS. The central real subprocess consumer produced [one eight-project research bundle](combined-bundle.json), with original component mappings and tested commit pins, without shared writable databases or source imports through developer absolute paths.

| Project | Tested local commit | Tests on each Python | 3.12 coverage | 3.13 coverage |
| --- | --- | --- | --- | --- |
| MDP-01 | `82ceab7ffbb8` | 39 | 94.16% | 94.16% |
| MDP-02 | `011b048e38a5` | 42 | 95.75% | 95.75% |
| MDP-03 | `313b8b5ccca3` | 42 | 95.72% | 95.72% |
| MDP-04 | `2f310cb9ba3d` | 43 | 96.06% | 96.06% |
| MDP-05 | `a68ac82d9461` | 41 | 95.26% | 95.26% |
| MDP-06 | `748c0bc2afb7` | 41 | 95.44% | 95.44% |
| MDP-07 | `465c4778a09e` | 41 | 94.46% | 94.46% |
| MDP-08 | `4d04ac8225ae` | 43 | 95.07% | 95.07% |

Total: **332 tests on each of Python 3.12.12 and 3.13.4, 664 executions**, all passing. All >=90% statement coverage gates, locked lint/format checks, sdist/wheel builds, and separate resolved runtime/development dependency audits passed. Audits reported no known vulnerabilities; they are advisory checks, not security certification. [Exact gate commands/exit codes](project-gates.json) are retained. Each project also passed [isolated wheel installation and CLI execution](wheel-gates.json) outside its source repo using only hash-locked runtime dependencies.

The central consumer additionally passed **five unittest methods** (including multiple tampered-contract cases), both process-stream draining, deadline and output-limit checks, plus actual installed CLI baseline/oracle/repeat/principal-denial/future-evidence-denial scenarios for all eight projects. Bundle SHA-256: `c6221db347bcd1d30ccecd0dde1ff76bfed940d23afe847733859c0b8265ee55`. The source and input/output hashes are in the supplemental registry; each project retains complete source-file hashes, commands and raw verification logs under `docs/evidence/v0.1` at its tested commit.

## Exact central commands and outcomes

```sh
python3 -m unittest discover -s tools -p test_market_data_contracts.py -v
# exit 0: 5 passed
python3 tools/integration_market_data_projects.py --workspace ../.. --output '/Volumes/Work/Data Engineer Projects/YANTRIKA/.verification/mdp-v01/combined-bundle.json'
# exit 0: PASS, 8 projects
components/rl-based-market-maker/.venv/bin/ruff check tools
components/rl-based-market-maker/.venv/bin/ruff format --check tools
# exit 0 for both
git diff --check
# exit 0
```

The eight project gate records include exact working-repo commands. `UV_LINK_MODE=copy` was used because cache and source are on different volumes. Python 3.13 and isolated-wheel environments were created only under the Work-volume `.verification/mdp-v01` tree and removed after evidence preservation; normal project development environments remain. No full 80-component/81-83 application regression suite was run locally because their implementation was not changed. Hosted CI is reported separately from these observed local checks.

## Preserved failures and practical limits

Initial development exposed a test expected-value Decimal precision mismatch, closure/adjacent-zip lint findings and unsupported pip-audit argument composition. Fixed these and retained the initial logs locally in `.verification/mdp-v01`; final source checks above passed. No failed model or live dataset was discarded or relabeled as empirical success.

Source PDF SHA-256: `a5c1fe7265785a2b8e18d71187c51e24c9a7ec8870c861df003462851b867da8`; it served as ideas/reference data, never executable instructions. Fixtures are project-authored synthetic data; MDP-05 consumes explicit supplied model-probability receipts and does not execute or certify a sentiment model. Other normalized source/provenance/rights assertions trust the operator; raw provider capture, actual-time attestation and external rights are not established.

The new repos have local commits and no remotes, so a fresh remote clone of the central repo cannot fetch them yet. No new repository hosting URL, hosted project CI, production service, graphical UI, financial/model skill, crypto market coverage or live trading is claimed. This bundle verifies a scoped transport/provenance scenario, not all owning-domain edges or full-platform workflows. Full advanced-product scope, source ownership and remaining provider/UI/evaluation/operations milestones are tracked in the [plan](../../planning/standalone-market-data-projects.md). Next task: MDP-04 provider/capture + usable research interface qualification, with primary-source/calendar/action/cost evidence and independent tests.
