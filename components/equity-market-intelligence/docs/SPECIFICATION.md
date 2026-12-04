# Equity Market Intelligence — local v0.1 contract

Requests declare symbol, sector, currency, IANA timezone, price_basis=`raw`, bars, actions, ordered unique expected_sessions and known_at. Bars provide aware observation/availability timestamps, positive OHLC, bounded integer volume and citation. An observation maps to a supplied session date in exchange local time; inconsistent OHLC, duplicate known daily bars and observations outside supplied sessions fail. This release takes the caller's session calendar and does not download a current exchange holiday schedule.

Actions have ex-date, positive new-shares/old-share split_factor, nonnegative dividend per post-split share, available_at and citation. There is one consolidated action per session. Actions are applied only when known. A first-row action lacks a prior price and fails; an action on an interior missing bar fails. Price return is split×close/previous_close−1; gross total return is split×(close+dividend)/previous_close−1. Gross dividend income is reinvested at ex-date close. The total-return index begins at 1; a missing expected session makes the intervening return and subsequent chained index unavailable.

Historical prices divide by cumulative later known split factors; historical volumes multiply by them. Dividend adjustments are not mixed into this split-only price column. Already adjusted provider prices are rejected to prevent double adjustment. Optional delisting metadata gives a known explicit terminal cash settlement after the last bar; an absent settlement is never assumed to be zero. Taxes, fees, intraday event order, FX, automated action corrections and live exchange feeds are outside v0.1.

Tests use a 2-for-1 split and one-unit post-split dividend to independently verify zero split-adjusted price return and 2% total return, plus timezone/session gaps and an explicit zero liquidation recovery.

## Common interface and failure behavior

`equity-market-intelligence run --file request.json` returns JSON with component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. Public SDK: `platform_equities.engine.analyze(request)`. Objects reject unexpected fields; numeric financial inputs must be exact strings or integers (no bool/float/nonfinite). Decimal calculations use a local 60-digit context. Audio measurements and bond prices/risk use explicitly tested binary64 arithmetic. JSON duplicate keys/nonfinite constants and requests over 10 MiB are rejected. SDK errors raise; CLI invalid/unavailable inputs exit 2 with a generic redacted message. No running HTTP service is deployed.

The example request is an executable contract fixture. Change source IDs/citations, currencies, units and all assumptions deliberately. Financial methods do not establish data authenticity or accounting/economic comparability. Offline operations do not silently contact a data vendor. Preserve the input hash, original files and availability assumptions for reproduction.

## Research and rights

The following primary references informed format/convention choices. Implementation scope above is authoritative for this release; feature parity or complete standards compliance is not claimed. No third-party transcript/audio/data corpus is redistributed.

- [S&P index-math reference](https://www.spglobal.com/spdji/en/methodology/article/index-mathematics-methodology/)
