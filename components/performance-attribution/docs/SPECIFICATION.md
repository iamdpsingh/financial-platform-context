# Performance Attribution — local v0.1 contract

Supply ordered dated sectors with fully invested nonnegative portfolio/benchmark weights, local returns, FX returns, fee_return and cash_flow=0. Base returns compound local and FX. Compute Brinson–Fachler allocation, selection and interaction; subtract explicit fees and expose each subperiod residual. Multi-period effects use a telescoping factor of prior portfolio growth×future benchmark growth, making linked effects sum to the compounded portfolio-minus-benchmark return. External cash flows require caller-split subperiods; nonzero unsplit flows fail instead of corrupting attribution. This is holdings/sector arithmetic over supplied valuations/benchmarks, not an automatic benchmark selector, tax/transaction attribution engine or empirical manager-skill measure.

## Common interface

`performance-attribution run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_attribution.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://www.cfainstitute.org/sites/default/files/-/media/documents/book/rf-lit-review/2019/rflr-performance-attribution.pdf) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
