# Global Economic Observatory — local v0.1 contract

Requests contain observations, indicator, period, known_at and countries. Each observation declares country, indicator, period, value/null, unit, definition, base_year, currency, frequency, seasonal_adjustment, publication/capture times and citation. Select the latest eligible publication for a country/indicator/period, only after both times are known. Comparison requires exactly compatible definition/unit/base-year/currency/frequency/adjustment signatures; no implicit FX, PPP conversion or rebasing. Missing countries and null observations remain explicit. The unweighted mean uses observed nonnull countries only and is not a population-weighted global aggregate. Duplicate country lists or ambiguous simultaneous revisions fail. This is a JSON comparison interface over supplied normalized data, not a web dashboard or worldwide live database.

## Common interface

`global-economic-observatory run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_observatory.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://datahelpdesk.worldbank.org/knowledgebase/articles/898599-indicator-api-queries) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
