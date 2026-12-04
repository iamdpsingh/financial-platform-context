> Current canonical location: [component folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/real-time-event-processing). The root repository is public; earlier repository-placement/privacy statements below describe the historical release.

# 69 — Real-Time Event Processing

Durable partitioned events, independent consumer groups, fenced delivery leases, replay, dead letters and transactional exact-decimal window sums. A captured-fact adapter preserves source, event, publication and capture provenance.

Local v0.1, Python 3.12/3.13. See [specification](docs/SPECIFICATION.md), [security boundaries](SECURITY.md) and [test evidence](docs/TEST_REPORT.md).

```sh
uv sync --locked
uv run pytest -q --cov=platform_events --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv build
```

The smoke script exercises actual installed CLI processes using temporary synthetic state. See `uv run real-time-event-processing --help` for commands and the specification for state/configuration contracts.

## Owner and license

MIT © Dhruv Pratap Singh. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/). See [LICENSE](LICENSE). Shared scope and progress are maintained in the owner's private financial-platform-context repository. Third-party dependencies retain their own licenses.

## Canonical component folder

Current development lives in [this folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/real-time-event-processing) within financial-platform-context. Run this project independently from this directory. Earlier separate-repository links and test reports are historical release evidence; repository visibility is governed by the root publication policy. See the root [registry](../../COMPONENT_REGISTRY.md) and [consolidated checks](../../README.md#development-and-verification).
