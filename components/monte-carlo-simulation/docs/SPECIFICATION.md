# Monte Carlo Simulation — local v0.1 contract

Declare seed, paths (2–100,000), per-asset mean returns, symmetric PSD covariance (up to 20 assets), signed weights and positive NAV. A bounded Cholesky construction supports consistent degenerate covariances and rejects negative/inconsistent ones. Python Random/gauss supplies reproducible pseudo-random draws within the pinned runtime; this is not cryptographic randomness or a cross-version bitstream promise. Return P&L mean/standard deviation, standard error/normal mean interval, quantiles, initial samples and analytic Gaussian moments. Zero covariance is deterministic; signed identical factors can cancel exactly. These are single-horizon arithmetic Gaussian returns, not realistic bounded prices or a calibrated tail/default model; simulated return draws can be below −1. Statistical/convergence tests on known moments do not validate real-market distributions.

## Common interface

`monte-carlo-simulation run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_montecarlo.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://docs.python.org/3/library/random.html) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
