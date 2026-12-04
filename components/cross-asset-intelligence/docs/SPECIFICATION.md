# Cross-Asset Intelligence — local v0.1 contract

Each asset supplies id/currency and dated local_total_return, fx_return_to_base, availability and citation. Returns must exceed −1; same-base-currency FX return must be zero. Base return is (1+local)(1+FX)−1. Compute a global intersection of known dates without filling missing sessions, report dropped dates and base returns, and compare each asset pair with an explicit nonnegative observation lag. Require at least three configured common pairs; constant/insufficient data returns null reasons. Pearson correlation and right-on-left beta use binary64 sample covariance/variance. Lag is measured in aligned observations, not calendar days; longer missing intervals require caller normalization. No correlation stability estimate, automatic FX feed, risk exposure map, causal relation or trading edge is inferred.

## Common interface

`cross-asset-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_crossasset.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://docs.python.org/3/library/statistics.html) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
