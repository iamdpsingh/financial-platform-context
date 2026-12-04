# Transaction Cost Simulator — local v0.1 contract

Inputs declare side, quantity, reference_price, half_spread, slippage_bps, impact_bps, volume, commission_bps/per_unit/minimum and quote_basis. Mid quotes add the supplied half-spread; executable quotes require zero half_spread to prevent double counting. Slippage is reference×bps/10,000; impact adds reference×impact_bps/10,000×sqrt(quantity/volume). Direction changes price adversely for buys/sells. Commission is max(minimum, executed_notional×bps/10,000+quantity×per_unit). Return every component, total cost versus reference and signed cash change. Nonpositive input/fill prices and invalid conventions fail. Outputs can retain full Decimal precision; a downstream tick/currency adapter must explicitly quantize and check lost value. The actual integration uses integer ticks/USD cents and proves no value was lost. Impact/fees are supplied assumptions, not calibrated or live venue costs.

## Common interface

`transaction-cost-simulator run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_costs.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://www.cmegroup.com/education/courses/introduction-to-futures.html) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
