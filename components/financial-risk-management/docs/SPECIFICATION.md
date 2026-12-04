# Financial Risk Management — local v0.1 contract

Supply positive NAV, unique signed position weights/counterparty/liquidation_days, fully aligned dated return scenarios and confidence strictly between 0/1. Portfolio loss is minus NAV×weighted return. VaR uses nearest-rank loss quantiles. ES averages exactly the worst (1−confidence)×N observations, using fractional boundary mass rather than accidentally averaging too many/few samples. All-gain samples can have negative loss VaR; no zero floor is silently imposed. Also expose gross leverage, maximum absolute position/NAV, absolute counterparty notionals and gross-weighted liquidation days. These are historical scenarios and operator liquidity/counterparty assumptions, not a forecast, default model, live risk feed, stress simulator or Basel certification.

## Common interface

`financial-risk-management run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_riskmetrics.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://www.bis.org/bcbs/qis/biiiimplmoninstr_jan15.pdf) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
