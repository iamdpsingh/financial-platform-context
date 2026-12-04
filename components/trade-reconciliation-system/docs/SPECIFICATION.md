# Trade Reconciliation System — local v0.1 contract

Supply internal/external execution arrays and a nonnegative tolerance. Normalize exact execution IDs, order/symbol/currency/side and quantity/price/fee. Identical duplicates are identified and counted once; conflicting duplicate IDs fail rather than choose arbitrarily. Missing executions and categorical/numerical mismatches become explicit breaks. Derived signed quantity and cash totals are compared by symbol/currency with no FX conversion or silent repair. Tolerance determines per-field break matching; cash differences may compound small accepted field differences and are still visible. This is a stateless reproducible break report, not fuzzy broker matching, external statement acquisition or a durable resolution-approval workflow.

## Common interface

`trade-reconciliation-system run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_reconciliation.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://www.sec.gov/about/reports-publications/beginners-guide-financial-statements) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
