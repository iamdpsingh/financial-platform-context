import array
import math
import wave

import pytest

from platform_acoustics.engine import analyze, audio, features


def write(path, samples, rate=8000, channels=1, width=2):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(width)
        out.setframerate(rate)
        out.writeframes(array.array("h", samples).tobytes())


def request(example, tmp_path, samples=None):
    path = tmp_path / "audio.wav"
    write(
        path,
        [8192 if (i // 10) % 2 == 0 else -8192 for i in range(8000)]
        if samples is None
        else samples,
    )
    return {**example, "wav_path": str(path)}


def test_known_pcm_measurements_and_repeatability(example, tmp_path):
    req = request(example, tmp_path)
    result = analyze(req)
    segment = result["segments"][0]
    f = segment["features"]
    assert (
        f["rms"] == 0.25
        and f["zero_crossing_rate"] == pytest.approx(799 / 7999, abs=1e-12)
        and f["silent_frame_fraction"] == 0
        and f["clipped_fraction"] == 0
    )
    assert (
        segment["same_speaker_baseline_delta"]["rms"] == 0
        and segment["linguistic"]["hesitation_tokens"] == 1
        and segment["linguistic"]["words_per_second"] == 4
    )
    assert analyze(req) == result and result["measurement_only"] is True
    assert "stress_score" not in result


def test_noise_silence_clipping_and_speaker_confounds(example, tmp_path):
    req = request(example, tmp_path, [0] * 4000 + [32767] * 4000)
    req["segments"] = [
        {"speaker": "CEO", "start_ms": 0, "end_ms": 500},
        {"speaker": "OTHER", "start_ms": 500, "end_ms": 1000},
    ]
    first, second = analyze(req)["segments"]
    assert (
        first["features"]["silent_frame_fraction"] == 1
        and second["features"]["clipped_fraction"] == 1
    )
    assert second["same_speaker_baseline_delta"] is None and first["linguistic"] is None
    assert features([100] * 200, 8000, 0.1)["zero_crossing_rate"] == 0
    # Held-out frequency/amplitude checks validate measurement, not stress labels.
    for frequency in (100, 200, 400):
        samples = [int(10000 * math.sin(2 * math.pi * frequency * i / 8000)) for i in range(8000)]
        f = features(samples, 8000, 0.001)
        assert f["rms"] == pytest.approx(10000 / 32768 / math.sqrt(2), abs=0.0001)


@pytest.mark.parametrize(
    "segments",
    [
        [{"speaker": "CEO", "start_ms": 0, "end_ms": 1001}],
        [{"speaker": "CEO", "start_ms": 500, "end_ms": 500}],
        [
            {"speaker": "CEO", "start_ms": 0, "end_ms": 600},
            {"speaker": "CFO", "start_ms": 500, "end_ms": 900},
        ],
    ],
)
def test_alignment_rejection(example, tmp_path, segments):
    with pytest.raises(ValueError):
        analyze({**request(example, tmp_path), "segments": segments})


def test_audio_bounds(example, tmp_path):
    path = tmp_path / "bad.wav"
    for rate, channels, width, samples in [
        (4000, 1, 2, [1] * 100),
        (8000, 2, 2, [1] * 100),
        (8000, 1, 1, [1] * 100),
        (8000, 1, 2, []),
    ]:
        write(path, samples, rate, channels, width)
        with pytest.raises(ValueError):
            audio(path)
    path.write_bytes(b"x" * 30000001)
    with pytest.raises(ValueError):
        audio(path)
    req = request(example, tmp_path)
    req["baselines"]["CEO"]["rms"] = "-1"
    with pytest.raises(ValueError):
        analyze(req)


def test_malformed_and_truncated_container(tmp_path):
    path = tmp_path / "bad.wav"
    path.write_bytes(b"not a wave")
    with pytest.raises(ValueError):
        audio(path)
    write(path, [1] * 8000)
    raw = path.read_bytes()
    path.write_bytes(raw[:100])
    with pytest.raises(ValueError):
        audio(path)
