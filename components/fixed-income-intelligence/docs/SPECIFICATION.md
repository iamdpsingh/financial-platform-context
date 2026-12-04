# Fixed Income Intelligence — local v0.1 contract

Inputs specify settlement, previous_coupon, ordered future coupon_dates, frequency (1/2/4/12), positive face, coupon_rate, currency, day_count and exactly one of yield or clean_price. The regular month/day schedule is explicit and validated, including consistent month ends. Settlement is on/after the previous coupon and before the first future coupon. No business-day adjustment, ex-coupon treatment, stub periods, callable/defaultable bonds or amortization is inferred.

Coupon payment is face×annual coupon/frequency; final payment adds principal. Dirty price discounts each future flow at (1+y/frequency) to fractional coupon periods remaining. Clean price subtracts accrued interest. ACT/ACT_regular accrual uses actual elapsed/full regular coupon-period days. 30E/360 clamps calendar days to 30; other conventions fail. Values are absolute amounts for the specified face, not necessarily per-100 quotes. Yield is a decimal nominal annual yield compounded at coupon frequency; negative yields within the compounding domain are permitted.

Clean-price inversion uses bounded bracketing and 150 bisection steps. Log-space price comparisons prevent long-schedule low-yield bracket overflow. Direct pricing uses binary64 and reports Macaulay/modified duration, convexity and positive DV01 magnitude. Finite-difference tests check duration/convexity against repriced bonds; par and zero-coupon examples independently check price/yield. Invalid numerical domains and unbracketed prices fail rather than return an arbitrary yield.

An optional ordered curve supplies positive years and continuously compounded zero_rate knots. Price using ACT/365F maturities with linear interpolation of log discount factors from D(0)=1; extrapolation is rejected. This separate curve convention is explicit and is not a bootstrapped market curve or credit-spread model.

The cross-repository integration in this repository verifies all ten new research components and invokes the existing ten-component foundation workflow. It uses installed sibling CLIs and synthetic data; it does not imply arbitrary financial or audio model validity.

## Common interface and failure behavior

`fixed-income-intelligence run --file request.json` returns JSON with component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. Public SDK: `platform_bonds.engine.analyze(request)`. Objects reject unexpected fields; numeric financial inputs must be exact strings or integers (no bool/float/nonfinite). Decimal calculations use a local 60-digit context. Audio measurements and bond prices/risk use explicitly tested binary64 arithmetic. JSON duplicate keys/nonfinite constants and requests over 10 MiB are rejected. SDK errors raise; CLI invalid/unavailable inputs exit 2 with a generic redacted message. No running HTTP service is deployed.

The example request is an executable contract fixture. Change source IDs/citations, currencies, units and all assumptions deliberately. Financial methods do not establish data authenticity or accounting/economic comparability. Offline operations do not silently contact a data vendor. Preserve the input hash, original files and availability assumptions for reproduction.

## Research and rights

The following primary references informed format/convention choices. Implementation scope above is authoritative for this release; feature parity or complete standards compliance is not claimed. No third-party transcript/audio/data corpus is redistributed.

- [Treasury pricing background](https://www.treasurydirect.gov/marketable-securities/understanding-pricing/)
- [Treasury actual-period accrual convention](https://www.govinfo.gov/content/pkg/CFR-2025-title31-vol2/xhtml/CFR-2025-title31-vol2-part306.html)
