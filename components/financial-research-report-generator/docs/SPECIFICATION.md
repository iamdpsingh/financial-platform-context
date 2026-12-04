# Financial Research Report Generator — local v0.1 contract

Requests specify title, known_at, facts and calculations. Facts have explicit kind/value/unit/citation/source_text/availability. Quotes must be exact substrings; numeric values must match a complete ASCII decimal/exponent token in supplied source text. This checks token presence, not semantic entity/period correctness or source authenticity. Calculation DAG order is explicit: prior numeric facts/calculations only. Sum/difference require matching units; ratio requires two compatible units, nonzero denominator and output unit ratio. No eval or arbitrary formula executes. Derived citations are retained, HTML/brackets/pipes escaped, and Markdown plus SHA-256 is deterministic. This is a local Markdown template engine, not PDF/Word formatting, autonomous research, legal source verification or unsupported generated analysis.

## Common interface

`financial-research-report-generator run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_reports.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://www.w3.org/TR/prov-o/) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
