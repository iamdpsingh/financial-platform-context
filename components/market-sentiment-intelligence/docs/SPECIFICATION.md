# Market Sentiment Intelligence — local v0.1 contract

Items carry entity, origin, story_key, publication/availability, score in [−1,1], confidence in [0,1], quote and citation. Declare as_of, half-life, max age and explicit origin weights. Filter unavailable/old/other-entity items; deduplicate within origin/story and reject conflicting duplicate annotations. Effective weight is source_weight×confidence×exp(−ln(2)×age/half_life). Return weighted mean or null when no weight remains, claimed origin count and largest-origin weight share to expose concentration. Origin identity/confidence and semantic sentiment are operator/model annotations, not calibrated reliability or proven independence. The real integration consumes an actual component 20 cited lexical score, preserving its limitations. No autonomous finance-language model, drift detector, truth judgment or price prediction is bundled.

## Common interface

`market-sentiment-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_sentiment.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://sraf.nd.edu/loughranmcdonald-master-dictionary/) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
