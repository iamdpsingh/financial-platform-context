# Portfolio Exposure Intelligence — local v0.1 contract

Each position declares kind, base_value, base_delta_exposure, currency/country/sector and optional fund lookthrough. Cash/equity/fund exposures use base value; futures/options use supplied signed delta exposure. Fund child weights must sum to one and replace the parent rather than double count it; signed leveraged child weights are supported within explicit bounds. Return net/gross exposure, gross leverage, category totals/fractions and market-value residual to NAV. Missing classification becomes UNKNOWN, not an inferred country/sector. All amounts are already in one base currency; currency labels identify risk classifications, not conversion rates. No automatic derivative Greeks, issuer resolution, nesting recursion or fund-holdings feed is provided.

## Common interface

`portfolio-exposure-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_exposure.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://www.bis.org/bcbs/publ/d457.htm) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
