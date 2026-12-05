# Standalone naming correction, publication and four new projects

Date: 2026-12-05, Asia/Kolkata. User explicitly required independent standalone product names without the arthaventure- prefix, separate GitHub publication for the previous eight, and four additional standalone quantitative products with shared details in this repo. ArthaVenture and other projects are optional consumers, not the product owner/name.

## Published independent repositories

All twelve are separate **PUBLIC / MIT** repos under iamdpsingh with default branch main. Actual remote main SHAs match clean local commits. [Remote verification](remote-verification.json) records observed names, URLs, visibility, licenses and SHAs; no repository link is invented. Each folder is directly under YANTRIKA, and no old prefixed project folder remains. The original eight source histories are preserved and the previous source commit is an ancestor of each new neutral commit. The archived backtesting-engine remains archived and unchanged; the new project uses backtesting-engine-from-scratch.

| ID | Public repository | Verified remote/local commit | Implementation status |
| --- | --- | --- | --- |
| MDP-01 | [10k-risk-language-detector](https://github.com/iamdpsingh/10k-risk-language-detector) | `c48cf0644d27` | v0.1 offline core; full product IN_PROGRESS |
| MDP-02 | [insider-trade-watcher](https://github.com/iamdpsingh/insider-trade-watcher) | `33ab98393172` | v0.1 offline core; full product IN_PROGRESS |
| MDP-03 | [options-flow-scanner](https://github.com/iamdpsingh/options-flow-scanner) | `b053b92999e1` | v0.1 offline core; full product IN_PROGRESS |
| MDP-04 | [crash-replay-stress-tester](https://github.com/iamdpsingh/crash-replay-stress-tester) | `51b1c8cbf4ff` | v0.1 offline core; full product IN_PROGRESS |
| MDP-05 | [earnings-call-tone-tracker](https://github.com/iamdpsingh/earnings-call-tone-tracker) | `322a3f581538` | v0.1 offline core; full product IN_PROGRESS |
| MDP-06 | [sector-correlation-heatmap](https://github.com/iamdpsingh/sector-correlation-heatmap) | `1d6dfe733684` | v0.1 offline core; full product IN_PROGRESS |
| MDP-07 | [dividend-cashflow-forecaster](https://github.com/iamdpsingh/dividend-cashflow-forecaster) | `e023a06f9d4d` | v0.1 offline core; full product IN_PROGRESS |
| MDP-08 | [order-book-visualizer](https://github.com/iamdpsingh/order-book-visualizer) | `3e0275cf6e3c` | v0.1 offline core; full product IN_PROGRESS |
| QSP-01 | [backtesting-engine-from-scratch](https://github.com/iamdpsingh/backtesting-engine-from-scratch) | `ae2010ca1f71` | Planning/setup; runtime NOT_STARTED |
| QSP-02 | [option-pricer](https://github.com/iamdpsingh/option-pricer) | `2bb0405cc35b` | Planning/setup; runtime NOT_STARTED |
| QSP-03 | [robust-strategy](https://github.com/iamdpsingh/robust-strategy) | `e53c59deee91` | Planning/setup; runtime NOT_STARTED |
| QSP-04 | [risk-model](https://github.com/iamdpsingh/risk-model) | `ec476d2f243c` | Planning/setup; runtime NOT_STARTED |

The GitHub connector has no repository-creation tool, so publication used the authenticated GitHub CLI. Exact publication operation per repo: `gh repo create iamdpsingh/<neutral-name> --public --source <local-folder> --remote origin --push --description <project-description>`. Local branches are main; no history rewriting or force push was used. CLI logs remain under YANTRIKA `.verification/standalone-publication-20261205`.

## Eight existing products: rename verification

Changed folder, distribution/CLI/module identities, current docs, package URLs, tests/CI and installed environment metadata. Existing models, calculations, fixtures and output oracle hashes are unchanged. Complete current source hashes and neutral-name evidence are retained in each published repo's `docs/PUBLICATION.md` and `docs/evidence/neutral-publication`. Historical original-prefix evidence is clearly labeled and preserved at its previous source commits, rather than rewritten to pretend it tested new names.

Observed local gates: **332 tests on each of Python 3.12.12 and 3.13.4 (664 executions)**, all passing, >=90% coverage in each project/version; neutral installed CLI and five schemas, locked Ruff lint/format, sdist/wheel builds and fresh isolated wheel installation/CLI outside the checkout all passed. [Exact rename commands/results](rename-gates.json) and [isolated-wheel commands/results](wheel-gates.json) identify the observed checks. Third-party uv lock package entries are unchanged from the earlier audited sets; no new advisory audit is inferred from that comparison. Published repository CI runs its actual dependency audit separately.

Initial move attempts exposed stale virtual-environment entry-point shebangs referencing former paths. Rebuilt the environment using `uv sync --locked --reinstall --python 3.12` and reran all final gates. Original failure logs are retained under `.verification/standalone-publication-20261205/initial-move-attempt`. Source code, private/runtime state and Git histories were preserved. Disposable Python 3.13/wheel verification environments are removed after preserving evidence; working development environments remain.

## Four new products: exact setup scope

QSP-01–QSP-04 have project-owned README, full purpose/inputs/outputs/failure/acceptance plan, proposed contracts, roadmap, security/contribution/agent instructions, original MIT/owner attribution, machine project metadata and a standard-library documentation validator/CI. `python3 tools/validate_docs.py` and staged `git diff --cached --check` passed locally in every new repo. These are planning/setup checks, not financial correctness, model/strategy performance or implemented runtime tests. Runtime implementation, SDK/API adoption, locks, functional/domain tests, providers, model artifacts, UI and operational qualification remain NOT_STARTED/pending as specified in each repo.

QSP-01 must own its event simulation and accounting from scratch, rather than relabeling an existing backtesting framework. Every project has its own full standalone scope and independent acceptance, with optional versioned reusable component boundaries. Scope is in the [QSP plan](../../planning/standalone-quant-projects.md) and [machine registry](../../../standalone-quant-projects.json).

## Combined consumer and central checks

The actual eight-CLI central consumer passed baseline/oracle, repeat, principal-denial and future-evidence-denial scenarios using the new neutral names/pinned commits. [Neutral research bundle](neutral-bundle.json) SHA-256: `81fbf17cf7e0e413a805b3d4c6b6ecb14c6b220f3b8de4bd1fdb54a000055b0b`. Five central unittest methods passed (including tampering/deadline/output-limit cases); tools Ruff lint/format and whitespace checks passed. [Consumer source hashes](consumer-source-hashes.json) identify tested implementation independently of this later evidence packet.

Exact central commands:

```sh
python3 -m unittest discover -s tools -p test_market_data_contracts.py -v
python3 tools/integration_market_data_projects.py --workspace ../.. --output '/Volumes/Work/Data Engineer Projects/YANTRIKA/.verification/standalone-publication-20261205/neutral-bundle.json'
components/rl-based-market-maker/.venv/bin/ruff check tools
components/rl-based-market-maker/.venv/bin/ruff format --check tools
git diff --check
```

All exited 0. Local Markdown link/whitespace/source-pin/remote validation is recorded before the final central commit. ArthaVenture consumer references were corrected without changing its original 83 component entries or context.lock.json, and its documentation validator/whitespace checks passed. Unrelated pre-existing ArthaVenture work remains uncommitted.

## Scope and remaining work

Original 01–83 IDs, canonical 01–80 implementations, 81–83 repos and archived histories are preserved. The supplemental project lists do not renumber original responsibilities. Common transport does not certify financial-semantic/domain compatibility. Full advanced-product acceptance for the eight remains IN_PROGRESS; the four new products are NOT_STARTED. No live execution, production deployment, classifier inference/model quality, profitability or market coverage is established by naming/publication. Next bounded task: QSP-01 from-scratch event/accounting kernel with independent reference-ledger and permission/temporal/failure tests.

## Observed hosted CI

All **twelve standalone repository workflows passed** at the published main commits. For MDP projects this includes their Python 3.12/3.13 functional/coverage, lint/format, example CLI, build and dependency-audit gates. For QSP projects this is documentation/setup validation only, not implemented runtime/finance/model testing. Exact workflow URLs, conclusions and head SHAs are retained in [hosted check records](hosted-project-checks.json).

| Project | Hosted result | Checked commit |
| --- | --- | --- |
| MDP-01 | [Passed workflow](https://github.com/iamdpsingh/10k-risk-language-detector/actions/runs/47532206834) | `c48cf0644d27` |
| MDP-02 | [Passed workflow](https://github.com/iamdpsingh/insider-trade-watcher/actions/runs/47532222695) | `33ab98393172` |
| MDP-03 | [Passed workflow](https://github.com/iamdpsingh/options-flow-scanner/actions/runs/47532237484) | `b053b92999e1` |
| MDP-04 | [Passed workflow](https://github.com/iamdpsingh/crash-replay-stress-tester/actions/runs/47532250096) | `51b1c8cbf4ff` |
| MDP-05 | [Passed workflow](https://github.com/iamdpsingh/earnings-call-tone-tracker/actions/runs/47532262544) | `322a3f581538` |
| MDP-06 | [Passed workflow](https://github.com/iamdpsingh/sector-correlation-heatmap/actions/runs/47532278101) | `1d6dfe733684` |
| MDP-07 | [Passed workflow](https://github.com/iamdpsingh/dividend-cashflow-forecaster/actions/runs/47532294914) | `e023a06f9d4d` |
| MDP-08 | [Passed workflow](https://github.com/iamdpsingh/order-book-visualizer/actions/runs/47532309864) | `3e0275cf6e3c` |
| QSP-01 | [Passed workflow](https://github.com/iamdpsingh/backtesting-engine-from-scratch/actions/runs/47532324945) | `ae2010ca1f71` |
| QSP-02 | [Passed workflow](https://github.com/iamdpsingh/option-pricer/actions/runs/47532339814) | `2bb0405cc35b` |
| QSP-03 | [Passed workflow](https://github.com/iamdpsingh/robust-strategy/actions/runs/47532353694) | `e53c59deee91` |
| QSP-04 | [Passed workflow](https://github.com/iamdpsingh/risk-model/actions/runs/47532368461) | `ec476d2f243c` |

The earlier central PR #1 was independently merged as `01a20db`; its full central checks passed. This naming/publication follow-up uses a new branch/PR and does not alter that completed review. New central follow-up CI is reported separately; prior green checks are not attributed to untested new commits.
