# Commodity Intelligence — local v0.1 contract

Requests supply contracts, observations, rolls, initial_contract, target_unit and known_at. Every contract has id, commodity, currency, physical quote unit, expiry and positive multiplier. One commodity/currency is required. Unit conversion permits only compatible physical dimensions: volume (barrel, US gallon, liter), mass (kg, metric_ton, troy_ounce), and energy (mmbtu to itself). Price divides by the original-unit/target-unit quantity factor; normalized multiplier multiplies by it, preserving contract notional. Currency, density and energy-to-mass conversions are never invented.

Observations contain contract, date, exact price, availability and citation. Negative prices are valid. Duplicate observations, post-expiry prices and disclosure dates before observation dates fail. Unknown observations are excluded at known_at. Every explicit roll has date/from/to in a contiguous ordered chain toward later expiry. Both contracts need known same-day prices; missing overlap fails. Active-contract gaps or expiry without a roll fail.

On the roll date, switch to the next contract. Back-adjust earlier normalized prices additively by each later roll's new-minus-old price gap, anchoring the final contract. This policy permits zero/negative prices and avoids ratio adjustment's division/sign problems. Back-adjusted values are analytical levels, not executable quotes, total returns, roll yield or a self-financing strategy. Rerunning with a later known roll can change historical adjusted levels; retain the input hash/as-of configuration when reproducing analysis.

No exchange market feed, automatic volume/open-interest roll rule, storage model, spot/futures equivalence, currency conversion or investment P&L engine is provided. Synthetic inputs are not current commodity prices.

## Common interface and failure behavior

`commodity-intelligence run --file request.json` returns JSON with component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. Public SDK: `platform_commodities.engine.analyze(request)`. Objects reject unexpected fields; numeric financial inputs must be exact strings or integers (no bool/float/nonfinite). Decimal calculations use a local 60-digit context. Audio measurements and bond prices/risk use explicitly tested binary64 arithmetic. JSON duplicate keys/nonfinite constants and requests over 10 MiB are rejected. SDK errors raise; CLI invalid/unavailable inputs exit 2 with a generic redacted message. No running HTTP service is deployed.

The example request is an executable contract fixture. Change source IDs/citations, currencies, units and all assumptions deliberately. Financial methods do not establish data authenticity or accounting/economic comparability. Offline operations do not silently contact a data vendor. Preserve the input hash, original files and availability assumptions for reproduction.

## Research and rights

The following primary references informed format/convention choices. Implementation scope above is authoritative for this release; feature parity or complete standards compliance is not claimed. No third-party transcript/audio/data corpus is redistributed.

- [Primary research on negative WTI prices](https://www.cftc.gov/sites/default/files/2022-05/WTIpaper_RP_resubmit_ada.pdf)
- [BIPM unit definitions](https://www.bipm.org/en/publications/si-brochure)
