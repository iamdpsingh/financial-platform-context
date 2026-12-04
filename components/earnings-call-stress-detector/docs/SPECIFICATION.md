# Earnings Call Stress Detector — local v0.1 contract

Requests specify a local wav_path and ordered nonoverlapping segments with speaker, start_ms, end_ms and optional text. Mono PCM16 WAV, 8–48 kHz, up to 300 seconds/30 MB is supported. Unsupported codecs, stereo, malformed/truncated containers, overlapping or out-of-range segments fail. Alignment is explicit caller annotation; no speech recognition, diarization or automatic forced alignment is claimed. SHA-256 identifies PCM bytes; citations include sample rate, sample indexes and times. Input JSON identifies the configured file path; saved results should be handled as potentially sensitive voice data.

For each interval, compute normalized RMS amplitude, sign-change zero-crossing rate, clipped-sample fraction and silent 20 ms-frame fraction at a configurable silence_rms threshold (default .01). RMS normalizes by 32768; clipping counts absolute PCM values at least 32767. Partial final windows count as one frame. Optional same-speaker baselines provide descriptive RMS/ZCR differences. Optional text adds word count, explicit hesitation-token count and words per second; it is not a transcript error or disfluency model.

Known synthetic square waves, silence, clipping and sine waves at held-out frequencies validate measurements and repeatability. They do not validate stress labels. The output always has measurement_only=true and offers no stress/deception/profit score. Speaker identity, channel gain, noise, clipping, language and speaking style confound interpretation. No trained stress model, clinical validity, cross-corpus evaluation, pitch/voice-quality model or held-out human stress validation is provided. Those require separately consented labeled data and an agreed evaluation protocol.

Only use recordings you are authorized to process. The CLI performs local bounded file analysis and opens no network connection. Audio/transcripts are not uploaded or retained by this component.

## Common interface and failure behavior

`earnings-call-stress-detector run --file request.json` returns JSON with component_id, contract=`local-analysis-v1`, canonical input_sha256 and result. Public SDK: `platform_acoustics.engine.analyze(request)`. Objects reject unexpected fields; numeric financial inputs must be exact strings or integers (no bool/float/nonfinite). Decimal calculations use a local 60-digit context. Audio measurements and bond prices/risk use explicitly tested binary64 arithmetic. JSON duplicate keys/nonfinite constants and requests over 10 MiB are rejected. SDK errors raise; CLI invalid/unavailable inputs exit 2 with a generic redacted message. No running HTTP service is deployed.

The example request is an executable contract fixture. Change source IDs/citations, currencies, units and all assumptions deliberately. Financial methods do not establish data authenticity or accounting/economic comparability. Offline operations do not silently contact a data vendor. Preserve the input hash, original files and availability assumptions for reproduction.

## Research and rights

The following primary references informed format/convention choices. Implementation scope above is authoritative for this release; feature parity or complete standards compliance is not claimed. No third-party transcript/audio/data corpus is redistributed.

- [Python PCM WAV API](https://docs.python.org/3/library/wave.html)
- [GeMAPS original research (context, not implemented here)](https://doi.org/10.1109/TAFFC.2015.2457417)
