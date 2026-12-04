# Financial Valuation Engine — local v0.1 contract

Action dcf requires assumptions with currency, cash_flows (1–50 annual end-period nominal FCFFs), discount_rate, terminal_growth, cash, debt and positive diluted shares. Amounts use a single declared currency and base unit. DCF is Σ FCFF_t/(1+r)^t plus FCFF_N×(1+g)/(r−g)/(1+r)^N. Cash minus debt bridges enterprise to equity; divide by diluted shares. Negative equity/FCFF is retained instead of floored. The output preserves discounted cash flows, terminal value/present value and terminal fraction, making the assumptions auditable.

WACC is bounded 0–1; terminal growth −.2–.2 and strictly below WACC. Negative cash/debt, nonpositive shares, mixed/invalid numeric inputs and an empty forecast fail. Cash flows must already be consistent FCFF, not FCFE mixed with WACC. Growth/reinvestment/economic validity is the caller's assumption, not inferred from a formula. No forecasts are generated from historical profitability.

Action sensitivity accepts the same base assumptions and explicit rate/growth lists (at most 20 each). Invalid r≤g cells are null with a reason; all other inputs validate. Action comparables takes currency, sector, peers and target_ebitda. Each peer has id, currency, sector, enterprise_value, ebitda and citation. Only same-currency/same-sector positive-EV/positive-EBITDA peers qualify. Return their exact median EV/EBITDA multiple, explicit exclusions and implied target enterprise value. No suitable peer causes an error; duplicate peers fail.

This is a transparent deterministic scenario calculator, not a price target recommendation, automatic peer research, intrinsic-value assurance or forecast-quality model. Synthetic hand calculations validate numerical implementation. The real 17 → 16 → 22 workflow preserves citations upstream and keeps all forecast and share-count assumptions explicit.

## Common interface and failure behavior

`financial-valuation-engine run --file request.json` returns JSON with component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. Public SDK: `platform_valuation.engine.analyze(request)`. Objects reject unexpected fields; numeric financial inputs must be exact strings or integers (no bool/float/nonfinite). Decimal calculations use a local 60-digit context. Audio measurements and bond prices/risk use explicitly tested binary64 arithmetic. JSON duplicate keys/nonfinite constants and requests over 10 MiB are rejected. SDK errors raise; CLI invalid/unavailable inputs exit 2 with a generic redacted message. No running HTTP service is deployed.

The example request is an executable contract fixture. Change source IDs/citations, currencies, units and all assumptions deliberately. Financial methods do not establish data authenticity or accounting/economic comparability. Offline operations do not silently contact a data vendor. Preserve the input hash, original files and availability assumptions for reproduction.

## Research and rights

The following primary references informed format/convention choices. Implementation scope above is authoritative for this release; feature parity or complete standards compliance is not claimed. No third-party transcript/audio/data corpus is redistributed.

- [Damodaran DCF framework](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/lectures/approach.html)
- [Terminal value](https://pages.stern.nyu.edu/adamodar/New_Home_Page/littlebook/terminalvalue.htm)
