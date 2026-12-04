# Economic Forecasting — local v0.1 contract

Supply a complete monthly period-start grid, observation vintages, origin cutoffs, horizon (1–24), model, season_length and known_at. Observation records include period/value/revision/citation and publication/capture times. Training selects latest publications actually known at each origin, never later revisions; missing interior training months fail. Horizons count forward from the last available observation, so a delayed series can produce a nowcast for a period already elapsed but not available. Truth evaluation uses the first released vintage known at the evaluation cutoff, separately from training. Report MAE/RMSE, a naive baseline comparison, optional conditional-normal 95% intervals from innovation variation, empirical interval coverage and explicit evaluation counts. Too few innovations yield no interval. Intervals assume a model/innovation process and are not calibrated guarantees. Synthetic trend/seasonal and leakage tests validate software, not real macro forecast skill. No trained ML model, automatic source download or live predictive evaluation is provided.

## Common interface

`economic-forecasting run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_forecasting.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://otexts.com/fpp3/toolbox.html) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
