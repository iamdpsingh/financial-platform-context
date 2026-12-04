> Current canonical location: [component folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/alternative-data-intelligence). The root repository is public; earlier repository-placement/privacy statements below describe the historical release.

# 07 — Alternative Data Intelligence

Aggregate alternative-data CSV adapters with rights assertions, coverage and missing cells.

Documented local v0.1, Python 3.12/3.13. [Specification](docs/SPECIFICATION.md) · [Acceptance gate](docs/ACCEPTANCE.md) · [Security boundaries](SECURITY.md) · [Test evidence](docs/TEST_REPORT.md).

```sh
uv sync --locked
uv run alternative-data-intelligence run --file examples/request.json
uv run pytest -q --cov=platform_alternative --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv build
```

Bundled examples/annotations are original synthetic data. Stateful examples write private local state; choose the component environment variable in the specification for isolation. No live provider connection, current market coverage, psychological/causal truth or predictive performance is established by software tests. Deferred capabilities are explicit in the specification.

## Owner and license

MIT © Dhruv Pratap Singh. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/). [License](LICENSE). The owner's shared financial-platform-context repository remains private. Dependencies retain their own licenses.

## Canonical component folder

Current development lives in [this folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/alternative-data-intelligence) within financial-platform-context. Run this project independently from this directory. Earlier separate-repository links and test reports are historical release evidence; repository visibility is governed by the root publication policy. See the root [registry](../../COMPONENT_REGISTRY.md) and [consolidated checks](../../README.md#development-and-verification).
