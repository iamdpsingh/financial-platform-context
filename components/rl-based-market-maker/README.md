# RL-Based Market Maker

Component **79**, developed in the consolidated [component folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/rl-based-market-maker). Local research v0.1 implementation. See the root [release record](../../docs/verification/components79-80/REPORT.md) for verified source, commands, results and release status.

The package provides actual tabular Q-learning, recorded validation-only selection across explicit trials, immutable final-seed quality commitments, fresh per-observation quote proposals, causal recorded-event replay with queue/latency assumptions, independent simulation risk controls and conventional quoting baselines.

**The selected candidate is unapproved:** the final 100-seed mean objective is **81.0931 ticks**, versus **89.0326** for inventory-skew. Its improvement lower bound is **-12.9290913**, below the frozen zero threshold. [All selection trials](docs/selected-policy.json) and [normal/stress/replay results](docs/release-evaluation.json) are retained. Correct software rejection is not model approval or evidence of empirical trading skill.

```sh
uv sync --locked --python 3.12
uv run rl-based-market-maker run --file examples/request.json
uv run python scripts/reproduce_release.py --phase select
uv run python scripts/reproduce_release.py --phase assess
uv run python scripts/smoke.py
uv run pytest -q --cov=platform_market_maker --cov-fail-under=90
```

CLI actions: `train`, `evaluate`, `select`, `assess`, `replay`, `quote`, all via `rl-based-market-maker run --file request.json`. SDK exports `Config`, `train`, `evaluate`, `quote`; recorded selection/assessment and replay APIs are in `platform_market_maker.protocol` / `.replay`. Quote outputs are simulation proposals requiring quality and external risk checks, with no live router.

[Specification](docs/SPECIFICATION.md) · [Acceptance](docs/ACCEPTANCE.md) · [Security](SECURITY.md) · [Predeclared release experiment](../../docs/planning/components79-80-release-contract.md). Earlier `candidate-model.json` / `evaluation.json` files retain the initial prototype's historical results; use `selected-policy.json` / `release-evaluation.json` for this release. Source-specific dual-version commands/raw results and actual 61/59/48/50 adapters are recorded centrally.

## Owner and license

Owned and maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/).

[MIT License](LICENSE). Profile attribution adds no extra restrictions. Dependencies, papers, datasets and external examples retain their own terms. Included tapes/models are original synthetic fixtures, not vendor market data.
