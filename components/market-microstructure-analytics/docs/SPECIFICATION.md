# Market Microstructure Analytics — local v0.1 contract

Supply already sorted unique bids/asks, tick_size, lot_size, depth_levels and executions with arrival_mid. Levels use positive integer ticks/lots. Compute absolute/relative spread, midpoint, aggregate depth and (bid−ask)/(bid+ask) imbalance. One-sided/empty inputs produce explicit null references, while locked/crossed snapshots are labeled rather than silently repaired. Executions declare side, positive quantity/price/reference and unique ID; signed slippage is (fill−arrival_mid) for buys and its negative for sells. Effective spread is twice signed slippage, cost is signed slippage×quantity. No quote timestamp alignment, hidden liquidity, inferred trade direction or realized spread without future quotes is invented; callers must supply aligned references.

## Common interface

`market-microstructure-analytics run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_microstructure.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://www.sec.gov/files/rules/final/2024/34-99679.pdf) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
