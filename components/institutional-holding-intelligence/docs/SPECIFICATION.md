# Institutional Holding Intelligence — local v0.1 contract

Action `ingest` takes metadata, an informationTable XML string, `complete` (strict boolean), and `value_unit` (`USD` or `USD_thousands`). Historical value units are never inferred from a date or magnitudes. Positions preserve CUSIP, class, shares/principal kind, put/call category, quantity, value and source element index. The quantity and value must be nonnegative. `HOLDING_ROOT` selects private immutable SQLite state. Source/capture timestamps, duplicate accession checks, checksum validation and explicit amendment chains follow the ledger contract. Replacement amendments replace the entire root; additive amendments add disclosed entries to that root. Conflicting independent originals for one manager/period fail.

Action `analyze` requires known_at, ordered from_period/to_period and an explicit CUSIP → canonical issuer map. It aggregates compatible class/quantity-kind/option positions only. The optional issuer split_factors multiply prior common-share quantities for comparison; principal and put/call positions are not treated as ordinary share splits. A factor applies to every non-option share class of that issuer, so callers must analyze separately when classes have different factors. CUSIP aliases may map to one issuer, but class labels must already be normalized.

A missing position means zero only when the corresponding snapshot is explicitly marked complete. Otherwise quantity/change is null and the status says incomplete_disclosure. Missing whole snapshots are reported separately. Completeness is an operator assertion, not something the parser verifies from an information table. Citations identify both filing versions, and no transaction date is inferred from quarterly holdings.

13F positions are delayed disclosures with a limited reporting scope. These outputs are not total institutional ownership, a complete portfolio, short exposure or observed trades. Automated cover-page/manager identity resolution, confidential holdings recovery, broad corporate-action inference and live collection remain future scope.

## Common interface and failure behavior

`institutional-holding-intelligence run --file request.json` returns JSON with component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. Public SDK: `platform_holdings.engine.analyze(request)`. Objects reject unexpected fields; numeric financial inputs must be exact strings or integers (no bool/float/nonfinite). Decimal calculations use a local 60-digit context. Audio measurements and bond prices/risk use explicitly tested binary64 arithmetic. JSON duplicate keys/nonfinite constants and requests over 10 MiB are rejected. SDK errors raise; CLI invalid/unavailable inputs exit 2 with a generic redacted message. No running HTTP service is deployed.

The example request is an executable contract fixture. Change source IDs/citations, currencies, units and all assumptions deliberately. Financial methods do not establish data authenticity or accounting/economic comparability. Offline operations do not silently contact a data vendor. Preserve the input hash, original files and availability assumptions for reproduction.

## Research and rights

The following primary references informed format/convention choices. Implementation scope above is authoritative for this release; feature parity or complete standards compliance is not claimed. No third-party transcript/audio/data corpus is redistributed.

- [SEC 13F instructions](https://www.sec.gov/servlet/sec/about/forms/form13f.pdf)
- [SEC technical specifications](https://www.sec.gov/submit-filings/technical-specifications)
