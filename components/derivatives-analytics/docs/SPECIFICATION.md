# Derivatives Analytics — local v0.1 contract

Actions price and implied-volatility take an option object with spot, strike, years, rate, dividend_yield, volatility and kind (call/put). European Black–Scholes–Merton assumes continuous rates/dividend yield and constant lognormal volatility. Prices/Greeks use binary64 and a normal CDF via erfc. Vega/rho are per unit change in volatility/rate; theta is calendar-time annual decay. At expiry or zero volatility the price is deterministic and Greeks are null rather than implying smooth derivatives at a kink. Implied volatility uses a bounded [0,5] bisection with explicit admissible-price checks; expiry IV is unidentified. Forward action takes nonnegative spot, rate, carry and years, returning S exp((r+carry)T). This is theoretical net carry, not a futures margin/P&L engine. American exercise, discrete dividends, volatility surfaces, negative-spot derivatives and calibrated market data are deferred. Acceptance uses independent standard call/put values, parity, finite-difference Greeks, boundaries and solver roundtrips.

## Common interface

`derivatives-analytics run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_derivatives.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://www.columbia.edu/~mh2078/FoundationsFE/BlackScholes.pdf) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
