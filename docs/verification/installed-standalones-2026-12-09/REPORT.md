# Installed workflows for all 15 standalone projects

Each revision below was exported from its repository's main branch into a clean temporary directory. A new Python 3.12 environment installed the resulting wheel and locked runtime dependencies. The smoke or CLI ran outside the source tree. No hosted model or paid service was used. The [command evidence](results.json) records observed and expected exit codes and the exact source.

For projects 84–95 the research CLI loaded an original synthetic fixture, then a separate workspace saved a result, created a backup, restored it, reproduced the same saved result and denied a read from an unauthorized principal. Projects 81–83 ran the repository's smoke script against the installed wheel. The upgrade check uses original synthetic data. Provider rights, real-world data coverage and empirical requirements remain in the release checklist.

| ID | Project | Tested revision | Verified workflow |
|---|---|---|---|
| 81 | Self-Improving AI Trading Agent | [`58c5e5753f`](https://github.com/iamdpsingh/self-improving-ai-trading-agent/commit/58c5e5753f9e3735876a0d858ca340877d8963bb) | Packaged smoke workflow |
| 82 | Advanced RAG System | [`02bde322ca`](https://github.com/iamdpsingh/advanced-rag-system/commit/02bde322ca7ed17b248267f0836681d40537fd56) | Packaged smoke workflow |
| 83 | Autonomous Research AI System | [`2d017fa2ec`](https://github.com/iamdpsingh/autonomous-research-ai-system/commit/2d017fa2ec984933be3bff94fa78bad878465cf8) | Packaged smoke workflow |
| 84 | 10-K Risk-Language Detector | [`4e8b5779ff`](https://github.com/iamdpsingh/10k-risk-language-detector/commit/4e8b5779ff9e15314a39bf2875d3c43fc7b1953a) | CLI example, recovery, access denial |
| 85 | Insider-Trade Watcher | [`b44a042f20`](https://github.com/iamdpsingh/insider-trade-watcher/commit/b44a042f20424e3838626fc942fce81a33ea7142) | CLI example, recovery, access denial |
| 86 | Options Flow Scanner | [`f6010b0d2b`](https://github.com/iamdpsingh/options-flow-scanner/commit/f6010b0d2b8e5115e1f1f57278bebb2a2233f76b) | CLI example, recovery, access denial |
| 87 | Crash Replay Stress-Tester | [`de45cdd1ff`](https://github.com/iamdpsingh/crash-replay-stress-tester/commit/de45cdd1ffba14d82da0020512bfc56d84aacbd4) | CLI example, recovery, access denial |
| 88 | Earnings-Call Tone Tracker | [`e964a2a87c`](https://github.com/iamdpsingh/earnings-call-tone-tracker/commit/e964a2a87c5ede47e930e808ce8ffd3a255a3ef1) | CLI example, recovery, access denial |
| 89 | Sector Correlation Heatmap | [`9092e76f44`](https://github.com/iamdpsingh/sector-correlation-heatmap/commit/9092e76f44f69d619d6b3677a0f14aa628c2e64a) | CLI example, recovery, access denial |
| 90 | Dividend Cashflow Forecaster | [`11a9e26701`](https://github.com/iamdpsingh/dividend-cashflow-forecaster/commit/11a9e26701e164e5920d040711cb731f0a9b9bb2) | CLI example, recovery, access denial |
| 91 | Order-Book Visualizer | [`388b82720f`](https://github.com/iamdpsingh/order-book-visualizer/commit/388b82720fa50c1e299a9f8af213318eee7c8140) | CLI example, recovery, access denial |
| 92 | Backtesting Engine from Scratch | [`afe1c196b8`](https://github.com/iamdpsingh/backtesting-engine-from-scratch/commit/afe1c196b89a72f32cffdb059c90144883f7d86d) | CLI example, recovery, access denial |
| 93 | Option Pricer | [`27bb533e31`](https://github.com/iamdpsingh/option-pricer/commit/27bb533e3187c63686550f56e29974c38d972785) | CLI example, recovery, access denial |
| 94 | Robust Strategy | [`ff2bba5ab1`](https://github.com/iamdpsingh/robust-strategy/commit/ff2bba5ab17641df536b93643030d1227d6d5df1) | CLI example, recovery, access denial |
| 95 | Risk Model | [`44c62f75bc`](https://github.com/iamdpsingh/risk-model/commit/44c62f75bc1651bfade49a52905687a8c264fe12) | CLI example, recovery, access denial |

Project 91's later [receipt replay review](https://github.com/iamdpsingh/order-book-visualizer/pull/5) adds offline reconstruction. Its Python 3.12 suite passed 96 tests. A public ETH/USD request captured five levels per side and replayed the same ladder. The temporary market-data receipt was discarded. The exact PR revision differs from the earlier installed workflow listed above.
