# Alternative Data Intelligence — local v0.1 contract

Supported kind labels are shipping, employment and search over the same explicit aggregate CSV schema: region,period,value,observed_units,eligible_units,available_at. Declare source, license, allowed_use=research, definition, unit, expected regions/periods and known_at. Coverage equals observed/eligible units and cannot exceed one; absent grid cells remain missing, not zero. Null values are distinct from absent cells. Duplicate region-period cells fail; source revisions must be normalized before ingestion. License/use and population denominators are operator assertions, not independently verified rights or sampling frames. Separate definitions/units cannot be mixed within one request. No population inference, automatic geographic de-biasing, AIS person/vessel tracking, satellite-image processing or employment/search vendor API is provided. All bundled data are original aggregate synthetic fixtures.

## Common interface

`alternative-data-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_alternative.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://www.w3.org/TR/prov-o/) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
