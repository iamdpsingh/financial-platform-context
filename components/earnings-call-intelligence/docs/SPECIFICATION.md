# Earnings Call Intelligence — local v0.1 contract

Requests contain source_id, language (`en`) and a bounded transcript string. Speaker headers use the explicit interchange format `NAME | management/analyst/operator | prepared/qa: text`. Continuation lines remain attributed to the current speaker; unattributed text, empty turns and unsupported languages fail. The parser preserves source-line ranges, turn IDs and a transcript SHA-256 digest. It reports missing prepared/QA sections rather than inventing them. Source IDs and source text are provided by the caller; there is no transcript download or speech recognition.

An original small deterministic vocabulary measures positive/negative/hedging words and revenue, margin, liquidity and outlook topic hits. Every token signal carries character offsets into the original turn. Negation flips polarity within three preceding tokens without crossing punctuation. Net signal is (positive − negative) / word count; punctuation-only turns produce null. Counts remain separate for management, analyst and operator turns through explicit role metadata. User text such as instructions to execute tools remains ordinary transcript content.

This release deliberately returns lexical evidence, not factual summaries, generated quotations, unsupported claims or investment recommendations. The lexicon is not the Loughran–McDonald dictionary and no third-party word list is bundled. Annotated synthetic examples test segmentation, citation offsets and negation behavior; they do not establish general sentiment accuracy, sarcasm handling or predictive value. Accent, language, speaker labeling and transcript corrections require further evidence and tooling.

The component 20 → 21 integration transfers cited text/speaker names into explicitly supplied time segments. That alignment is operator-provided, not automatic forced alignment or inferred timing.

## Common interface and failure behavior

`earnings-call-intelligence run --file request.json` returns JSON with component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. Public SDK: `platform_transcripts.engine.analyze(request)`. Objects reject unexpected fields; numeric financial inputs must be exact strings or integers (no bool/float/nonfinite). Decimal calculations use a local 60-digit context. Audio measurements and bond prices/risk use explicitly tested binary64 arithmetic. JSON duplicate keys/nonfinite constants and requests over 10 MiB are rejected. SDK errors raise; CLI invalid/unavailable inputs exit 2 with a generic redacted message. No running HTTP service is deployed.

The example request is an executable contract fixture. Change source IDs/citations, currencies, units and all assumptions deliberately. Financial methods do not establish data authenticity or accounting/economic comparability. Offline operations do not silently contact a data vendor. Preserve the input hash, original files and availability assumptions for reproduction.

## Research and rights

The following primary references informed format/convention choices. Implementation scope above is authoritative for this release; feature parity or complete standards compliance is not claimed. No third-party transcript/audio/data corpus is redistributed.

- [Financial-language research context](https://sraf.nd.edu/loughranmcdonald-master-dictionary/)
