# Standalone market-data project components

## Confirmed user direction - 2026-12-05

Develop eight advanced independent projects from the supplied market-data PDF, each in its own repository and sibling project folder directly under YANTRIKA. Each is also a reusable component of the combined financial platform. The user explicitly requested this central repository update. This extends the earlier workspace arrangement for these supplemental projects only; existing IDs 01-83, canonical 01-80 source locations, three AI projects, TRAYAK and financial-crime boundaries remain unchanged.

Use supplemental identifiers MDP-01 through MDP-08. The original 83 IDs remain traceable and required; these projects extend mapped workflows rather than create duplicate numbered responsibilities. The [machine registry](../../standalone-market-data-projects.json) records each actual local repository, tested commit, implementation-file hashes, fixture hashes, interfaces and remaining status. The canonical names are neutral standalone identities; published repository URLs and tested commit/file pins are recorded in the machine registry. All eight are IN PROGRESS as full projects; offline research-core qualification is a narrower milestone.

## Projects and owning boundaries

| ID | Independent repository / YANTRIKA folder | Related original IDs | New application capability |
| --- | --- | --- | --- |
| MDP-01 | 10k-risk-language-detector | 17,6,24 | Cited body Item 1A extraction and one-to-one paragraph comparison |
| MDP-02 | insider-trade-watcher | 18,17,72 | Officer/common-purchase screening, revision selection and first-eligible clusters |
| MDP-03 | options-flow-scanner | 28,25,68 | Snapshot activity ranking and defined same-expiry moneyness skew |
| MDP-04 | crash-replay-stress-tester | 61,63,51,25 | Adjusted-price fixed-allocation paths, drawdown and observed/unobserved recovery |
| MDP-05 | earnings-call-tone-tracker | 20,31,73,25 | Same-executive/section comparisons of pinned model probability receipts and pre-call returns |
| MDP-06 | sector-correlation-heatmap | 29,25,54 | Consecutive observed return-pair alignment and rolling matrices with undefined cells |
| MDP-07 | dividend-cashflow-forecaster | 51,25,68,72 | Revision-aware payable-month declared/estimated gross income calendars |
| MDP-08 | order-book-visualizer | 32,43,42,61 | Sequence-safe absolute level replay, gaps/resync and binned displayed-depth frames |

No project owns a second canonical ledger. Portfolio forecasts cannot post cash; chain screens do not own pricing models; transcript comparisons do not claim a classifier was executed; book frames do not grant execution authority. Source records, mappings and model receipts are explicit host-trusted assertions until provider/domain qualification. Central `components.json` continues to catalog the original implemented component folders; the supplemental registry is separate so existing source verifiers and IDs remain compatible.

## Adopted first-release contracts

Each project independently installs on Python 3.12/3.13 with uv locks, Pydantic v2 strict validation, exact Decimal money, JSON CLI/library entry points, exported Draft 2020-12 schemas, source/policy manifests, deterministic research outputs and human-readable Markdown reports. These choices are scoped to the new projects, not a forced rewrite of the existing platform. Tests run offline on original synthetic fixtures. CI pins official action commits, read-only permissions and a >=90% statement coverage regression gate; tests alone do not prove financial/model quality or production readiness.

- `mdp-request-v1`: dataset ID, aware UTC cutoff/mode, bounded normalized records and domain options. Each record carries independent public/capture times, rights state, optional archived-publication proof assertion and normalized payload SHA-256. The engine does not acquire data or invent capture receipts.
- `mdp-policy-v1`: a separately supplied trusted local principal/source/rights policy. Retrieved text cannot alter it. No remote IAM, host-owner resistance or cryptographic authorship is claimed.
- `mdp-result-v1`: project/version, deterministic input/policy/principal-bound run ID, input/policy/output hashes, actual generated-at time, cutoff/mode, eligible source IDs, warnings and domain calculations. All money is transported as strings; correlation alone uses binary64 with explicit 1e-12 reference tolerance.
- `mdp-bundle-v1`: the central consumer combines eight separately produced results with tested commits and related original IDs. This read-only research bundle is one contract milestone, not all-83 production integration or domain-semantic equivalence to local-analysis-v1/captured-fact-v1.

Filter authorization, rights and knowledge eligibility before payload parsing/calculation. Fail closed for unknown rights, integrity failure, empty evidence, malformed/extra fields, duplicate keys, nonfinite values and naive/non-UTC timestamps. SYSTEM_KNOWN requires public and actual capture times <= cutoff. PUBLIC_HISTORY requires archived-publication evidence when capture is later. An independently hosted IAM/capture system must verify those assertions before deployment.

Source limits: 2 MB request/policy files, 4,000 records and tighter domain bounds; monetary input at most 34 significant digits, lexical exponent magnitude <=18 and value magnitude <=1e18. Decimal arithmetic runs in a 60-digit local context; repeating results may round. Output is capped at 8 MB. The central consumer drains both child streams under a shared byte limit and deadline, checks tested source pins/file hashes, repeats the fixture output and verifies principal/future-evidence denials. It never imports source via developer absolute paths or writes sibling databases.

## Source gap assessment

Inspected baseline: financial-platform-context `9606f8652102cf706b12ec5667fd9267082763e0`, including package metadata, actual engine exports, relevant examples and tests. Existing XML numeric facts (17), Form 4 transactions (18), lexical/TF-IDF turns (20), pricing/IV/Greeks (28), supplied-return correlations (29), snapshot diagnostics (32), retained local feed (43), event replay (61), actual dividend accounting (51) and Taylor stress (63) do not constitute the complete new applications. Each independent repo's `docs/SPEC.md` records its specific missing capability and deliberate application ownership. No original component implementation is silently replaced, no missing capability is hidden behind an adapter label, and no upstream test is claimed rerun here.

## Current engineering references

Primary documentation reviewed for this task:

- [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/): use locked environments and explicit dependency upgrades.
- [Pydantic strict validation](https://docs.pydantic.dev/latest/concepts/strict_mode/): reject unintended type coercion; add stricter decimal-string and UTC rules for these contracts.
- [SEC developer resources](https://www.sec.gov/about/developer-resources): source-specific fair access and data formats must be qualified before automated live acquisition.

GitHub action release tags were resolved directly from the official Git repositories and pinned to commits. Actual locked versions are in each `uv.lock`; latest/trending tooling is not a substitute for versioned behavior and measured workload evidence. This research did not authorize or perform live market-data collection.

## Remaining advanced-project milestones

All eight still require provider-specific immutable capture/revision storage and rights checks, richer independently evaluated domain workflows, usable accessible charting/research UIs, observed performance/cost targets, deployment identity/entitlements and operational recovery evidence. MDP-01 needs broader filing-layout/semantic evaluation; MDP-02 needs qualified raw Form 4 normalization; MDP-03 needs licensed chain history and stale-data qualification; MDP-04 needs real calendar/corporate-action/cost/coverage experiments; MDP-05 needs executed model inference with frozen quality evaluation and licensed transcripts; MDP-06 needs market calendars/proxy universe evidence and graphical interaction; MDP-07 needs primary declaration/entitlement/reconciliation evidence; MDP-08 needs a persistent venue-qualified recorder and graphical playback. JSON/Markdown cores do not close those requirements.

Adopt Arrow/Parquet, DuckDB/Polars, service orchestration or distributed transport only for measured workloads with ownership/migration evidence. AI-generated interpretations remain proposals; independently enforced permissions, model admission and trading risk controls stay authoritative. No live trading, crypto-coverage expansion or production qualification is established by this release.

## Reproduce the combined offline contract

Install each registered standalone project from its own folder using `uv sync --locked --python 3.12`, then run from the central repo:

```sh
python3 -m unittest discover -s tools -p test_market_data_contracts.py -v
python3 tools/integration_market_data_projects.py --workspace ../.. --output /tmp/mdp-bundle.json
```

`../..` resolves to YANTRIKA from this central checkout; callers elsewhere pass their actual workspace root. The registry checks local commit identity and registered implementation-file integrity before execution. The consumer runs installed pinned standalone checkouts; the root 80-component CI does not implicitly clone/run these eight. Their own repository CI verifies independent core gates.

Historical core evidence: [initial research cores](../verification/market-data-projects-v01/REPORT.md). Current neutral-name source/publication evidence: [publication report](../verification/standalone-publication-20261205/REPORT.md). Next: qualify MDP-04's provider/capture and usable research interface with point-in-time calendar/adjustment evidence, then use the same release discipline for each project. Broader combined platform workflows need explicit domain adapters, consumer migrations and independent qualification after this initial bundle.
