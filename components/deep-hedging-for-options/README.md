# Deep Hedging for Options

Component **80**: independently runnable neural-hedging research software in the consolidated [component folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/deep-hedging-for-options). Local research v0.1 implementation. See the root [release record](../../docs/verification/components79-80/REPORT.md) for verified source, commands, results and release status.

The implementation trains a two-hidden-layer neural policy through a self-financing cash/stock recurrence with transaction costs, funding, position/notional limits, a loss latch and terminal liquidation. It supports short European calls/puts, declared GBM scenarios and supplied test paths. Frozen evaluation compares the learned hedge with conventional delta hedging and no hedge, reports error/cost/tail distributions, and explicitly approves or rejects a predeclared research-quality gate.

**The recorded candidate is unapproved:** final mean squared hedging error is **1.5997957**, versus **0.7186567** for delta hedging. Its improvement lower confidence bound is negative. The component's working training/validation capability does not turn that failed model into a promoted strategy. [Full results](docs/release-evaluation.json).

```sh
uv sync --locked --python 3.12
uv run deep-hedging-for-options run --file examples/request.json
uv run python scripts/reproduce_release.py --phase train
uv run python scripts/reproduce_release.py --phase assess
uv run python scripts/smoke.py
uv run pytest -q --cov=platform_deep_hedging --cov-fail-under=90
```

CLI actions: `train`, `evaluate`, `assess`, `evaluate_paths`, `hedge`. Each uses `deep-hedging-for-options run --file request.json`. [Specification](docs/SPECIFICATION.md) defines exact fields/limits and observation examples. SDK exports `Config`, `train`, `evaluate`, `evaluate_paths`, `assess` and `hedge`. These are local simulation/research proposals; no live router is present.

[Acceptance](docs/ACCEPTANCE.md) · [Security](SECURITY.md) · [Predeclared release protocol](../../docs/planning/components79-80-release-contract.md). The full model, validation history, frozen final-seed/path-count commitment, all final/stress outcomes and negative quality decision are retained. Source-specific commands/results are saved in the root release evidence.

## Owner and license

Owned and maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/).

[MIT License](LICENSE). Owner/profile attribution is informational and adds no license restrictions. Dependencies, papers, datasets and third-party examples retain their own terms; no third-party model code/data was copied into this implementation.
