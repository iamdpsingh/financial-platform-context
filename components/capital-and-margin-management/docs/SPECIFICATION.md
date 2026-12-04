# Capital and Margin Management — local v0.1 contract

Supply a known/effective rule version/citation, initial/maintenance rates, max leverage and collateral haircuts. Collateral is explicit base-currency value by declared kind; unrecognized kinds and duplicate IDs fail. Positions provide signed base notionals; margin uses their absolute gross amount. Available capital is min(equity, haircut-adjusted collateral), avoiding counting overlapping capital twice. New risk needs initial margin and a positive equity/leverage check; maintenance breach triggers a call up to initial margin. Equality at the stated limits passes. No implicit FX, netting, portfolio offsets, real exchange schedules or regulatory capital model is supplied; this rule contract is hypothetical simulation input.

## Common interface

`capital-and-margin-management run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_margin.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://www.cmegroup.com/solutions/risk-management/performance-bonds-margins/faq-performance-bonds-margins.html) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
