# Market Regime Detection — local v0.1 contract

Supply ordered unique dated known returns, trailing window, annualization, bullish/bearish compound-return thresholds, volatility threshold, confirmation count and known_at. Warmup has unknown state. On each row use only its trailing history: compound returns for trend and sample standard deviation×sqrt(annualization) for volatility. Volatile takes precedence, then bullish/bearish, otherwise sideways. A candidate must persist for the configured confirmations before changing state. Tests prove prefix invariance and label/transition examples; later input cannot alter earlier labels unless the caller changes earlier observations. This is a deterministic batch replay of an online rule, not a persisted trained HMM, retrospectively smoothed history, optimal threshold calibration or validated market-state/return predictor. No time-separated real-market accuracy is claimed.

## Common interface

`market-regime-detection run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_regimes.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
