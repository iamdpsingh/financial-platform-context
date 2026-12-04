> Current canonical location: [component folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/institutional-holding-intelligence). The root repository is public; earlier repository-placement/privacy statements below describe the historical release.

# 19 — Institutional Holding Intelligence

Versioned 13F positions and split-aware changes between explicit reporting periods.

Documented local v0.1 scope, Python 3.12/3.13. [Specification](docs/SPECIFICATION.md) · [Acceptance criteria](docs/ACCEPTANCE.md) · [Security](SECURITY.md) · [Test evidence](docs/TEST_REPORT.md).

```sh
uv sync --locked
uv run institutional-holding-intelligence run --file examples/request.json
uv run pytest -q --cov=platform_holdings --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv build
```

Disclosure examples write only to private local state. Use the component root environment variable described in the specification to select an isolated directory.

All bundled examples and annotations are synthetic and original. Tests assess the stated software contract; they do not establish financial prediction or human stress validity. See the specification for supported formats and deferred capabilities.

## Owner and license

MIT © Dhruv Pratap Singh. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/). [License](LICENSE). Shared scope/progress is kept in the owner's private financial-platform-context repository. Dependencies retain their own licenses.

## Canonical component folder

Current development lives in [this folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/institutional-holding-intelligence) within financial-platform-context. Run this project independently from this directory. Earlier separate-repository links and test reports are historical release evidence; repository visibility is governed by the root publication policy. See the root [registry](../../COMPONENT_REGISTRY.md) and [consolidated checks](../../README.md#development-and-verification).
