# Prop Firm Intelligence — local v0.1 contract

Supply rule version/effective time/citation, IANA timezone, initial balance, daily/total loss fractions, static-initial/trailing-balance/trailing-equity total basis, balance-at-reset/equity-at-reset daily basis, target, minimum days and fee. Samples carry balance, open P&L, costs and traded flag; equity is balance+open P&L−costs (costs must not already be deducted twice). Every new local day requires an explicit midnight sample; the engine does not invent an unobserved reset value. Check equity against daily and total floors, latch any sampled breach, count traded days and report target achievement plus balance change after the external fee. Equality at a floor passes in this selected policy. DST uses the host IANA data. No current firm preset, full-day path inference, future rule validity, pass probability or vendor entitlement is claimed. The primary firm reference is context, not the implemented hypothetical schedule.

## Common interface

`prop-firm-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_propfirm.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://ftmo.com/en/trading-objectives/) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
