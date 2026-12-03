# Ten research components — local v0.1 completion

Completed 2026-12-03 (Asia/Kolkata). IDs 17, 16, 18, 19, 20, 21, 22, 25, 26 and 27 implement the next ten roadmap entries. Each is independently runnable in its own public MIT repository. The private central context remains separate.

| ID | Component | Tests | Statement coverage | Evidence commit | Remote CI |
| --- | --- | --- | --- | --- | --- |
| 17 | [Financial Filing Intelligence](https://github.com/iamdpsingh/financial-filing-intelligence) | 17 | 100.00% | [5fb5926](https://github.com/iamdpsingh/financial-filing-intelligence/commit/5fb5926d3488312d7b9716e53460574d616e0376) | [Passed](https://github.com/iamdpsingh/financial-filing-intelligence/actions/runs/47136401836) |
| 16 | [Corporate Fundamental Analysis](https://github.com/iamdpsingh/corporate-fundamental-analysis) | 12 | 100.00% | [5b05ec5](https://github.com/iamdpsingh/corporate-fundamental-analysis/commit/5b05ec54a9279d3e614c6e9b42b210b1dc208d1d) | [Passed](https://github.com/iamdpsingh/corporate-fundamental-analysis/actions/runs/47136426321) |
| 18 | [Insider Cluster-Buy Radar](https://github.com/iamdpsingh/insider-cluster-buy-radar) | 8 | 100.00% | [c7007f5](https://github.com/iamdpsingh/insider-cluster-buy-radar/commit/c7007f5d64adee10bd748c87f7a7e1eb8b2d72a3) | [Passed](https://github.com/iamdpsingh/insider-cluster-buy-radar/actions/runs/47136677137) |
| 19 | [Institutional Holding Intelligence](https://github.com/iamdpsingh/institutional-holding-intelligence) | 12 | 99.63% | [32458dc](https://github.com/iamdpsingh/institutional-holding-intelligence/commit/32458dcbe618c20f80c49c5a003249b02bb25bef) | [Passed](https://github.com/iamdpsingh/institutional-holding-intelligence/actions/runs/47136480036) |
| 20 | [Earnings Call Intelligence](https://github.com/iamdpsingh/earnings-call-intelligence) | 11 | 100.00% | [b5b3aa3](https://github.com/iamdpsingh/earnings-call-intelligence/commit/b5b3aa36983fd098cf1b54f23a7734067138263e) | [Passed](https://github.com/iamdpsingh/earnings-call-intelligence/actions/runs/47136513379) |
| 21 | [Earnings Call Stress Detector](https://github.com/iamdpsingh/earnings-call-stress-detector) | 9 | 98.72% | [f9926e6](https://github.com/iamdpsingh/earnings-call-stress-detector/commit/f9926e60b393e72ef8d602b4554eb9c1c4996498) | [Passed](https://github.com/iamdpsingh/earnings-call-stress-detector/actions/runs/47136544123) |
| 22 | [Financial Valuation Engine](https://github.com/iamdpsingh/financial-valuation-engine) | 12 | 100.00% | [6410c8e](https://github.com/iamdpsingh/financial-valuation-engine/commit/6410c8e5d47783875fb83c17229dcbeb7d915fc4) | [Passed](https://github.com/iamdpsingh/financial-valuation-engine/actions/runs/47136576479) |
| 25 | [Equity Market Intelligence](https://github.com/iamdpsingh/equity-market-intelligence) | 15 | 99.43% | [ebe9d3e](https://github.com/iamdpsingh/equity-market-intelligence/commit/ebe9d3e9fba68fe916a94ffa2207fe1942836e2c) | [Passed](https://github.com/iamdpsingh/equity-market-intelligence/actions/runs/47136603885) |
| 26 | [Commodity Intelligence](https://github.com/iamdpsingh/commodity-intelligence) | 16 | 99.37% | [853d249](https://github.com/iamdpsingh/commodity-intelligence/commit/853d249cd0b83c53835c13d3912655396c57fd69) | [Passed](https://github.com/iamdpsingh/commodity-intelligence/actions/runs/47136627193) |
| 27 | [Fixed Income Intelligence](https://github.com/iamdpsingh/fixed-income-intelligence) | 14 | 98.95% | [0c9cba4](https://github.com/iamdpsingh/fixed-income-intelligence/commit/0c9cba43f1fb8fb74a6b4b1e72f1ef92a59257a4) | [Passed](https://github.com/iamdpsingh/fixed-income-intelligence/actions/runs/47136823504) |

126 tests passed in the ten new local suites. Previously recorded suites contain 337 tests, giving 463 across twenty completed local scopes. The previous ten full suites were not rerun in this batch; their actual foundation integration was rerun locally and in the pinned research CI. Statement coverage is not branch coverage or a model-validity score.

Each new repository passed locked Python 3.12/3.13 CI, lint/format, ≥90% coverage, actual installed-CLI smoke, dependency audit (no known vulnerabilities reported), and source/wheel build. Local benchmarks each performed 100 synthetic operations within the declared 10,000 ms regression budget. Disclosure benchmarks deliberately measure idempotent re-ingestion. Wheel MIT expressions/license files/author attribution and GitHub PUBLIC/MIT metadata were verified. Source SHAs and final evidence commits are both preserved in verification.json.

## Actual integration

[Raw local result](integration-results.txt) · [Pinned nineteen sibling revisions](integration-versions.json). Component 27 CI executes the actual twenty-component verification after its own Python matrix. All siblings are installed from locked environments; protocol mocks do not substitute for siblings in this workflow.

- 17 ingests cited synthetic XBRL facts and preserves a pre-amendment as-of snapshot after a later replacement.
- An explicit adapter maps the cited facts into 16, checking EPS 1, balance residual 0 and free cash flow 130. Forecast/share assumptions remain explicit.
- 22 values the constant 130 annual FCFF example at enterprise value 1300, equity 1100 and 11 per share under the declared 10% WACC/zero growth assumptions.
- 18 identifies two independent reported purchasers with total value 400; 19 finds zero share change after a stated 2-for-1 split.
- 20 emits cited speaker turns/negation. Their text and names pass to 21 with explicitly supplied time alignment and known synthetic PCM RMS .25. This is not automatic forced alignment or human stress validation.
- 25 verifies zero split-adjusted price return and 2% gross dividend return; 26 verifies negative-price-compatible unit conversion/roll adjustment; 27 verifies par bond price and price-to-yield roundtrip.
- The existing ten-component event/model/agent/IAM/audit/data workflow also passes, including worker restart and input redelivery with one inference/publication. It is a separate foundation scenario, not an assertion that every research output is already integrated into its event or audit contracts.

## Material release boundaries

These are the scoped local v0.1 contracts documented in each specification and acceptance gate. Full 78-component functionality and production readiness remain separate work.

- 17 supports a bounded SEC-oriented XBRL/iXBRL numeric subset. General PDF/HTML, full transformations, NSE/BSE adapters and live collection coverage are deferred; the SEC acquisition test is a protocol fixture, not proof of a live download.
- 18 uses explicit USD Form 4 purchases and conservative duplicate/joint-owner rules. 19 requires historical value units, issuer mappings, completeness assertions and split assumptions; it does not infer total ownership or trades.
- 20 uses an original small deterministic English lexicon. 21 measures PCM/linguistic features with manual alignment and same-speaker descriptive baselines; there is no validated stress, deception or return classifier, and no human-labeled stress evaluation is claimed.
- 16/22 implement explicit historical ratios and assumption-driven valuation; forecasts, peer suitability and economic validity are not automated. 25/26 consume supplied market observations/actions/calendars/rolls. 27 covers regular plain fixed-rate bonds with named day counts/curve conventions and binary64 risk, excluding credit/default/callability/stubs.

Progress: 20/78 documented local v0.1 components completed; 58 not started. Next roadmap entry: 28 — Derivatives Analytics. No production service or live trading action was performed.
