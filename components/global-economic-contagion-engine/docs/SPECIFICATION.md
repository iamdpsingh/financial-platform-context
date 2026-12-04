# Global Economic Contagion Engine — local v0.1 contract

Declare country IDs, unique directed weights, nonnegative exogenous shock, damping in [0,1), steps (1–100) and positive tolerance. Outgoing allocations per country cannot exceed one. At each step transmit current mass×damping×weight; absorb the untransmitted remainder locally. Return absorbed/remaining mass and a conservation residual, per-country absorption and cumulative walk exposure. Cycles are supported with damping; stop at tolerance or the step bound and report convergence honestly. Cumulative walk exposure counts repeat visits and can exceed initial mass; it is not additional conserved economic damage. Source links carry citations but weights are explicitly hypothetical. No calibrated input-output/equilibrium model, causal estimate, endogenous feedback law or empirical forecast performance is claimed.

## Common interface

`global-economic-contagion-engine run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_contagion.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://arxiv.org/abs/1401.4704) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
