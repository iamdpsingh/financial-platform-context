# Global Event Impact Engine — local v0.1 contract

An event supplies id, occurred_at, available_at, shock, shock_unit and citation. Each channel supplies asset, matching shock_unit, response_unit, coefficient, assumed_at, future horizon, explicit supporting/contradicting evidence and an assumption explanation. Known-at checks reject future event/evidence/assumptions; horizons must follow occurrence. Hypothetical response is shock×coefficient, with all units and evidence retained. Counterevidence changes the status to contested_hypothesis. At least one source is required, but a citation does not validate a coefficient. These are operator-built scenarios, not calibrated causal effects, probabilities or trading forecasts. Graph/supply paths can inform a declared coefficient only through an explicit adapter/assumption; no causal relationship is manufactured from correlation.

## Common interface

`global-event-impact-engine run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_impact.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://arxiv.org/abs/1401.4704) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
