> Current canonical location: [component folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/intelligence-command-centre). The root repository is public; earlier repository-placement/privacy statements below describe the historical release.

# Intelligence Command Centre

Component **78** of the Global Financial Intelligence & Quantitative Trading Platform. Independent local Python library and JSON CLI, scoped v0.1.

```sh
uv sync --locked
uv run intelligence-command-centre run --file examples/request.json
uv run pytest -q --cov=platform_command --cov-fail-under=90
```

[Specification](docs/SPECIFICATION.md) · [Acceptance](docs/ACCEPTANCE.md) · [Verification](docs/TEST_REPORT.md) · [Security](SECURITY.md). Inputs/fixtures are original synthetic data. Results use local-analysis-v1 with component ID and input hash. Decimal inputs are strings/integers, never binary JSON floats. Shared context at revision `3bb0c688f876f6d905f60fc1d0fb08042bf3db56` remains in the separate private context repository. Existing parsing/CLI/private-store utilities are reused from this owner's tested components 54/42; this component's model and tests are new. No sibling is a required runtime dependency.

## Full workspace verification

With the sibling repositories checked out at `docs/integration-versions.json` revisions:

```sh
uv run python scripts/verify_workspace.py --workspace .. --python 3.12 --output /tmp/component-checks-312
uv run python scripts/verify_workspace.py --workspace .. --python 3.13 --output /tmp/component-checks-313
```

This runs every component's declared suite, lint/format, actual CLI smoke, available benchmark, dependency audit and package build. Each component/version has an isolated environment and coverage database. Clean pinned Git sources are required; `--allow-dirty` is explicitly a local preview, never release evidence. CI repeats both complete matrices and stores raw check artifacts. The integrated workflow also tests maximum accepted ID handoffs and rejection after registry validation fails.

## Local browser interface

Import authorized supplied snapshots using the CLI contract, then run:

```sh
uv run intelligence-command-centre-serve --root PRIVATE_ROOT --auth-file PRIVATE_AUTH_JSON --port 8780
```

Open `http://127.0.0.1:8780`. Use the native browser credential prompt with a configured username and a high-entropy token (at least 32 characters); the private 0600 auth JSON maps that username to the token's SHA-256 hash. The optional `--iam-url http://127.0.0.1:PORT` validates entered IAM session tokens against component 75 on every request. No cookie session or live trading endpoint is exposed. See the specification for setup, authorization, clock, outage and token-revocation limits.

To repeat optional browser checks against the bundled synthetic fixture:

```sh
npm ci
npx playwright install chromium
uv run python scripts/browser_qa.py
```

[Browser/accessibility evidence](docs/browser-results.json) · [Applied web guidance](docs/WEB_GUIDANCE.md). Screenshots use explicitly labeled original synthetic UI fixtures, separate from the actual 78-component integration evidence.

![Desktop overview with synthetic snapshots](docs/images/desktop.png)

![Mobile authorized snapshot view](docs/images/mobile.png)

## Owner and license

Owned and maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/).

[MIT License](LICENSE). Profile links are informational attribution, not extra license terms; third-party dependencies retain their own licenses.

## Canonical component folder

Current development lives in [this folder](https://github.com/iamdpsingh/financial-platform-context/tree/main/components/intelligence-command-centre) within financial-platform-context. Run this project independently from this directory. Earlier separate-repository links and test reports are historical release evidence; repository visibility is governed by the root publication policy. See the root [registry](../../COMPONENT_REGISTRY.md) and [consolidated checks](../../README.md#development-and-verification).
