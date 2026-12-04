# Supply Chain Intelligence — local v0.1 contract

Requests declare companies, supplier→customer links, source, known_at, effective_at and max_depth (1–6). Links need explicit input_share in [0,1], valid interval, source availability and citation. Incoming supplier input shares for each customer cannot exceed one; the remainder is reported as unmapped coverage. Follow directed simple paths, multiplying the supplied shares; cycles are listed and not recursively repeated. Exploration is bounded. Expired/future/unknown links do not become usable relationships. Path products are not automatically summed into a company-wide total because overlapping paths can double count exposures. Shares, units and definitions are supplied assumptions; no missing suppliers, substitutes, capacity shocks or causal losses are inferred. The real graph→supply adapter deliberately maps only asserted supplies edges and adds explicit share assumptions.

## Common interface

`supply-chain-intelligence run --file request.json` returns component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. SDK entry: `platform_supply.engine.analyze(request)`. Financial inputs use finite exact decimal strings or integers, not bool/binary floats. Decimal arithmetic uses a local 60-digit context; model/statistical functions explicitly use binary64. Unexpected fields, duplicate JSON keys, nonfinite constants, malformed dates/timestamps and JSON requests over 10 MiB fail. CLI invalid/unavailable inputs exit 2 with redacted error text; SDK errors raise. Input hashes identify configured requests and do not authenticate data truth.


## Research and rights

[Primary design reference](https://arxiv.org/abs/1401.4704) informed format or methodological choices. It is context, not a claim of standards compliance, dataset rights, vendor integration or empirical validation. No third-party news/transcript, geopolitical, market or personal corpus is redistributed. Source IDs, rights, annotations and numerical assumptions must be reviewed by the operator. The executable example request and independent expected outputs in tests/smoke define the supported contract.
