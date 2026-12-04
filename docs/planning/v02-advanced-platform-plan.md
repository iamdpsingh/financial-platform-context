# v0.2 Advanced Platform Plan — Modern ML/DL/RL & Live-Ready Data Connectors

Date: 2026-12-04. Authorized by the user to advance `financial-platform-context` and components 01–80 beyond the v0.1 local/research baseline.

## Baseline & Gap Summary

The v0.1 baseline (`1e1148f`) verified all 80 component folders (`1,224` tests per Python version on 3.12/3.13) using lightweight packages (`argon2-cffi`, `cryptography`, `defusedxml`, `duckdb`, `fastapi`, `numpy`, `prometheus-client`, `pydantic`, `scipy`, `uvicorn`). Most v0.1 engines rely on deterministic heuristics, local JSON fixtures, or linear/tabular models.

The v0.2 upgrade advances the platform across two axes while preserving all existing v0.1 interfaces (`captured-fact-v1`, `local-analysis-v1`), MIT licensing, Dhruv Pratap Singh attribution, and strict offline-reproducible CI gates:

1. **Live-Ready External Data & Filing/News Connectors:** Plug-in HTTP/WebSocket connectors with rate limiting, ETag/cursor checkpoints, secret-alias resolution (Component 75), provenance/rights tagging, and deterministic offline replay cassettes so `pytest` never requires internet access.
2. **Modern ML/DL/RL & Quantitative Stacks:** Real statistical, econometric, NLP, gradient-boosted, convex optimization, and deep/RL pipelines with versioned artifacts (`finplatform-model-v2`), purged walk-forward / held-out validation, and explicit calibration/fallback limits.

## Shared v0.2 Contracts

### `connector-source-v2`
- **Fields:** `connector_id`, `provider` (e.g. `sec_edgar`, `fred`, `yahoo_finance`, `alpha_vantage`, `rss_news`, `nse_bse`), `endpoint`, `auth_secret_alias` (resolved via Component 75 or explicit env override, never logged), `rate_limit_per_sec`, `max_retries`, `cursor_state`, `rights_declaration`, `replay_fixture_path` (optional offline recording).
- **Invariants:** Explicit `published_at` vs `captured_at` UTC timestamps, SHA-256 raw payload capture before parsing, exponential backoff on HTTP 429/5xx, strict SSRF/host allowlist validation, and deterministic offline replay mode for tests.

### `finplatform-model-v2`
- **Supported Runtimes:** `linear_v1` (backwards-compatible), `sklearn`, `lightgbm`, `xgboost`, `hmmlearn`, `arch`, `statsmodels`, `pytorch_state_dict`, `onnx`, `transformers_local`.
- **Metadata & Safety:** `model_id`, `version`, `framework`, `artifact_sha256`, `feature_schema`, `target_schema`, `train_digest`, `validation_digest`, `holdout_digest`, `calibration_metrics`, `pit_cutoff_utc`. Arbitrary `pickle` loading from untrusted sources is forbidden unless explicit trusted-local digest verification passes; prefer JSON/safetensors/ONNX/state-dict weights.

## Phased Execution Plan

| Phase | Target Components | Key Upgrades |
| --- | --- | --- |
| **Phase 0** | Shared context & `tools/` | v0.2 specs (`connector-source-v2`, `finplatform-model-v2`), `D060`, selective `--ids`/`--slugs` verification in `tools/verify_components.py`. |
| **Phase 1** | `68`, `69`, `70`, `71`, `72`, `17`, `01`, `25`–`28` | Live-ready async `httpx`/`websockets` connectors (SEC EDGAR, FRED, market OHLCV/options, RSS/news), `pyarrow`/`polars` + `duckdb` PIT feature store, multi-source reconciliation, live-capable filing/market normalization. |
| **Phase 2** | `01`–`32` | HMM + Bayesian change-point regimes (`30`), GARCH/EGARCH + SARIMAX/VAR (`14`, `28`), SVI/SABR vol surfaces (`28`), NSS yield curves (`27`), Kalman/cointegration/PCA (`29`), FinBERT/ONNX NLP sentiment & semantic deduplication (`01`, `08`, `20`, `21`, `31`), `networkx` graph intelligence (`04`, `05`, `09`). |
| **Phase 3** | `73`, `74`, `33`–`40`, `67`, `79`, `80` | Multi-framework model serving with drift & shadow routing (`73`), async agent DAGs (`74`), LightGBM/XGBoost alpha + purged CV + Deflated Sharpe (`33`–`38`, `67`), PPO/SAC market making (`79`), Heston/CVaR PyTorch deep hedging (`80`). |
| **Phase 4** | `41`–`66` | `cvxpy` Black–Litterman / HRP / CVaR optimization (`52`), EVT & copula tail risk (`54`, `55`, `63`, `64`), vectorized `polars` backtester (`47`), Almgren–Chriss execution (`45`, `49`), multi-agent digital twin (`60`). |
| **Phase 5** | `78` + End-to-End CI | Multi-panel terminal UI, WebSocket streaming, live connector health & secret status, model/strategy explorer, full cross-component integration & Playwright checks. |

## Verification Policy

Every upgraded component must continue to pass `uv sync --locked`, `ruff check`, `ruff format --check`, `pytest` with `>=90%` statement coverage (using deterministic offline fixtures/recordings for network connectors), `scripts/smoke.py`, `pip-audit`, and `uv build` on Python 3.12 and 3.13.
