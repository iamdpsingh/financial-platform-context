# Insider Cluster-Buy Radar — local v0.1 contract

Action `ingest` accepts metadata plus Form 4/4-A ownership XML and requires an explicit `currency: USD` price convention. `INSIDER_ROOT` selects private immutable state. Metadata and knowledge-time behavior follow the disclosed ledger contract: accession/entity/period/available_at/source_url, actual local capture, exact duplicate replay, checksum validation and explicit unbranched amendment parents. This component permits replacement amendments only; partial Form 4 amendment merging is outside v0.1.

Only non-derivative transactions with code P, acquired side A, positive shares and a known positive price qualify. Grants, sales, option exercises, derivative-table entries and unknown/zero prices do not. The issuer must match metadata. Reporting-owner identity uses CIK. A joint-owner report is excluded from the independent-insider count; it cannot manufacture a cluster. Identical transaction fingerprints across reports are conservatively deduplicated. Truly separate otherwise identical transactions may therefore be undercounted; no counterparty inference is made.

Action `analyze` takes known_at, window_days (1–90, default 10), minimum_insiders (2–20, default 2), and minimum_value (default 0). For each issuer and observed transaction end date, it considers the inclusive window ending on that date. It sums disclosed shares × price using exact decimals, requires distinct independent insider CIKs and returns every qualifying overlapping window with original citations, document hashes and availability. Transactions after their own disclosure date fail. Reporting delay does not change the transaction date or imply contemporary public knowledge.

A cluster means concentrated reported purchases under the selected rules. It does not establish intent, legality, information advantage, open-exchange execution rather than private purchase, or predictive returns. There is no automatic SEC feed, alert service or non-USD conversion.

## Common interface and failure behavior

`insider-cluster-buy-radar run --file request.json` returns JSON with component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. Public SDK: `platform_insiders.engine.analyze(request)`. Objects reject unexpected fields; numeric financial inputs must be exact strings or integers (no bool/float/nonfinite). Decimal calculations use a local 60-digit context. Audio measurements and bond prices/risk use explicitly tested binary64 arithmetic. JSON duplicate keys/nonfinite constants and requests over 10 MiB are rejected. SDK errors raise; CLI invalid/unavailable inputs exit 2 with a generic redacted message. No running HTTP service is deployed.

The example request is an executable contract fixture. Change source IDs/citations, currencies, units and all assumptions deliberately. Financial methods do not establish data authenticity or accounting/economic comparability. Offline operations do not silently contact a data vendor. Preserve the input hash, original files and availability assumptions for reproduction.

## Research and rights

The following primary references informed format/convention choices. Implementation scope above is authoritative for this release; feature parity or complete standards compliance is not claimed. No third-party transcript/audio/data corpus is redistributed.

- [SEC ownership XML specification](https://www.sec.gov/files/info/edgar/ownershipxmltechspec-v3.pdf)
- [SEC transaction-code instructions](https://www.sec.gov/files/rules/final/34-28869.pdf)
