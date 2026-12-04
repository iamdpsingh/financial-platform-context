# Corporate Fundamental Analysis — local v0.1 contract

The request contains `statements` and an aware `known_at`. Each statement specifies entity, fiscal start/end, currency, publication and capture timestamps, revision identity, numeric values and one citation per supplied field. Available fields are revenue, cost_of_revenue, operating_income, net_income, assets, liabilities, equity, cash, debt, current_assets, current_liabilities, operating_cash_flow, capex and shares. Monetary fields are already normalized to one explicit currency/base unit. Shares must be consistent weighted-average shares for EPS. Capex uses a positive cash-outflow convention.

The result includes gross, operating and net margins; current ratio; debt/equity; EPS; free cash flow; and an assets minus liabilities minus equity residual. `debt_to_equity` specifically uses supplied interest-bearing debt, not all liabilities. Missing numerators or nonpositive denominators return null with an unavailable-ratio marker. Free cash flow is operating cash flow minus positive capex. A balance residual is reported rather than silently repaired. Negative equity/net income are allowed.

Statements become eligible only after both publication and capture. For the same entity/period, the latest eligible publication wins, with capture as a secondary order; a later capture of an older publication cannot replace a restatement. Duplicate revision identities and ambiguous simultaneous versions fail. No FX conversion is invented. Revenue growth is withheld when currency differs, periods overlap or fiscal duration differs by more than seven days. Duration matching is a conservative comparison guard, not automatic annualization or a guarantee of economic comparability.

This is a deterministic calculation library/CLI, with no statement scraping, automatic taxonomy mapping, investment score or financial prediction. The real integration explicitly maps component 17 cited facts into this contract and passes operating cash flow/capex to component 22; forecast assumptions and weighted-average shares remain explicit synthetic inputs.

## Common interface and failure behavior

`corporate-fundamental-analysis run --file request.json` returns JSON with component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. Public SDK: `platform_fundamentals.engine.analyze(request)`. Objects reject unexpected fields; numeric financial inputs must be exact strings or integers (no bool/float/nonfinite). Decimal calculations use a local 60-digit context. Audio measurements and bond prices/risk use explicitly tested binary64 arithmetic. JSON duplicate keys/nonfinite constants and requests over 10 MiB are rejected. SDK errors raise; CLI invalid/unavailable inputs exit 2 with a generic redacted message. No running HTTP service is deployed.

The example request is an executable contract fixture. Change source IDs/citations, currencies, units and all assumptions deliberately. Financial methods do not establish data authenticity or accounting/economic comparability. Offline operations do not silently contact a data vendor. Preserve the input hash, original files and availability assumptions for reproduction.

## Research and rights

The following primary references informed format/convention choices. Implementation scope above is authoritative for this release; feature parity or complete standards compliance is not claimed. No third-party transcript/audio/data corpus is redistributed.

- [SEC statement guide](https://www.sec.gov/about/reports-publications/beginners-guide-financial-statements)
