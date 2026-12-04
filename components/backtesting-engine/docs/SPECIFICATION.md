# Backtesting Engine — local v0.1 contract

Supply initial cash/currency, dated session bars, signals, fee_per_share, slippage_bps and participation. Signals declare decision/availability and nonnegative integer target shares; execution may use only signals strictly available before a bar open, never the same close/open. Bars explicitly separate open/close/availability, volume, split, dividend, tradability and terminal cash recovery. Apply split and post-split dividend before trading; cap fills by participation and available cash/long inventory. Mark at close, keep cash/quantity/equity and costs exact. A nontradable terminal bar requires explicit recovery and forbids later bars; no missing delisting is assumed zero. Fractional inventory from splits may remain even though targets are integer shares. Signals/universe/prices are supplied and must themselves be unbiased; no automatic strategy generation, shorting, market impact, multi-asset execution or empirical profitability is claimed.

## Common interface

`backtesting-engine run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_backtest.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
