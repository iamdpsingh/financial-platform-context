# Bull vs. Bear AI Debate — local v0.1 contract

Provide question, known_at, evidence, bull and bear. Evidence has exact source body/quote, availability, source ID and operator stance. Both roles receive the same known evidence set. Arguments explicitly reference evidence and opposing argument IDs; unsupported/unavailable references or invented quotations fail. Each role can be a supplied structured list or `auto`. The deterministic auto adapter develops literal source-quoted statements from matching/neutral operator stances and abstains without evidence. It does not invent rebuttals. The separate judge counts distinct cited sources and references to opposing argument IDs; it does not assess semantic rebuttal strength or choose an investment winner. No LLM/provider is bundled, and autonomous AI argument generation/semantic judging remain deferred. Source instructions stay quoted data. Synthetic citation tests do not establish investment reasoning quality.

## Common interface

`bull-vs-bear-ai-debate run --file request.json` returns component_id, contract=`local-analysis-v1`, input_sha256 and result. SDK: `platform_debate.engine.analyze(request)`. Financial inputs are finite exact decimal strings/integers within the documented helper bounds, not bool/binary floats. External decimals are capped at 34 digits/18 exponent places; internal arithmetic uses a 60-digit context. Statistical/solver functions explicitly use binary64. Unknown fields, duplicate JSON keys, nonfinite constants and requests over 10 MiB fail. Invalid/unavailable CLI operations exit 2 with generic redacted errors; SDK errors raise. State failures are not silently converted into successful execution.


## Evidence and rights

[Primary design reference](https://www.w3.org/TR/prov-o/) informs conventions or scope; it is not a claim of complete standard/venue compliance, current rules, data rights or empirical validity. No third-party corpus, personal account or vendor market dataset is redistributed. Source metadata, model assumptions, roles and benchmark/rule choices must be reviewed by the operator. Tests and the executable example define the bounded release contract.
