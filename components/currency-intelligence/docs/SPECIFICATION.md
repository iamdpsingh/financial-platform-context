# Currency Intelligence — local v0.1 contract

Declare reference_currency, target_currency, quotes, positions, known_at, max_age_seconds and minor_units. Quotes specify currency units_per_reference, observation/availability times and citation. One reference star is required; duplicate/reference-self quotes, nonpositive rates or availability before observation fail. Unknown/stale quotes are excluded and a needed missing currency fails closed. A source→target rate is target_units_per_reference/source_units_per_reference. Positions preserve signed amounts and source citations; sum exact converted values before HALF_EVEN rounding at the specified minor units (0–8). No arbitrary FX path selection, triangular arbitrage repair, bid/ask execution or automatic currency rounding table is inferred. Quote freshness is relative to the explicit known_at cutoff, not the machine's current date. Currency codes are three uppercase ASCII letters, not a validated list of current legal currencies.

## Common interface

`currency-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_fx.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://www.ecb.europa.eu/stats/exchange_rates/html/index.en.html) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
