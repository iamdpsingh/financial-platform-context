# RL-Based Market Maker

Component **79**, developed in the consolidated [financial-platform-context](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/rl-based-market-maker) repository. **In progress:** actual tabular Q-learning and synthetic evaluation are implemented; full component acceptance and empirical validation are not complete.

The current candidate performs below the conventional inventory-skew baseline on the recorded synthetic held-out scenarios. It is a research candidate, not a promoted trading policy. [Evaluation results](docs/evaluation.json) include every recorded normal and stress scenario, baselines and descriptive uncertainty.

```sh
uv sync --locked --python 3.12
uv run rl-based-market-maker run --file examples/request.json
uv run python scripts/demo.py
uv run rl-based-market-maker run --file .local/evaluation-request.json
uv run pytest -q --cov=platform_market_maker --cov-fail-under=90
```

[Specification](docs/SPECIFICATION.md) · [Acceptance and remaining work](docs/ACCEPTANCE.md) · [Security](SECURITY.md). No network data or live execution is used. One component is an independently runnable project folder; it is not a separate Git repository.

## Owner and license

Owned and maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/).

[MIT License](LICENSE). Profile links are informational attribution and do not add restrictions. Dependencies and external data retain their own terms.
