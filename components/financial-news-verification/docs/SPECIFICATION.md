# Financial News Verification — local v0.1 contract

Claims are explicitly annotated entity/metric/period/unit/value records. Sources supply id, origin, URL, body and availability. Evidence binds claim_id to source_id and an exact start/end/quote/value annotation; spans must reproduce the source text and the numeric annotation must match a complete ASCII number token in the quote (decimal/exponent form; no substring matching or implicit thousands-separator conversion). Compare exact numeric values, group supporting/contradicting origins and require at least two claimed origins for corroborated_reports. Mixed support/counterevidence yields disputed; only supplied contradictory evidence yields contradicted_by_supplied_evidence; insufficient evidence yields unresolved. These are evidence states, not truth labels. The operator must establish semantic entity/unit/period matching, source authority and origin independence; the code does not infer them from adjacent text. No autonomous semantic claim extractor, fact-checking model or accuracy on real news is claimed.

## Common interface

`financial-news-verification run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_verification.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://www.w3.org/TR/prov-o/) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
