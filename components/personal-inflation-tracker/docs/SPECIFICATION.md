# Personal Inflation Tracker — local v0.1 contract

Provide base_receipt/current_receipt (id/date/currency/csv), an explicit one-to-one item_map, and CPI base/current values with matching dates/citation. CSV columns are sku,quantity,pack_size,unit,unit_price, where unit_price is the price of one pack. Convert purchased quantity to base units and price to price per base unit. A fixed base-quantity Laspeyres comparison isolates price/pack changes from current quantity changes. Units/currency/date order must match; substitutions require explicit mapping and no hidden quality adjustment is inferred. Missing items fail by default; matched-only mode returns a matched-subset index and base-expenditure coverage, not a full basket estimate. Compare personal inflation against the explicitly supplied CPI dates/levels. This v0.1 parses annotated structured CSV only; image OCR, tax/discount allocation, fuzzy item matching, general receipt layouts and automatic CPI downloads are deferred. No receipt leaves the local machine.

## Common interface

`personal-inflation-tracker run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_inflation.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://www.bls.gov/opub/hom/cpi/calculation.htm) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
