"""Exploratory PCM measurements; no stress, deception or trading classifier."""

import array
import math
import sys
import wave
from pathlib import Path

from .common import digest, integer, num, obj, precision, rows, text


def audio(path):
    path = Path(path)
    if path.stat().st_size > 30_000_000:
        raise ValueError("Audio byte limit")
    try:
        with wave.open(str(path), "rb") as reader:
            rate = reader.getframerate()
            frames = reader.getnframes()
            if (
                reader.getsampwidth() != 2
                or reader.getnchannels() != 1
                or reader.getcomptype() != "NONE"
                or not 8000 <= rate <= 48000
                or not 1 <= frames <= rate * 300
            ):
                raise ValueError("Require mono PCM16, 8–48kHz, at most 300 seconds")
            raw = reader.readframes(frames)
            if len(raw) != frames * 2:
                raise ValueError("Truncated audio")
    except (wave.Error, EOFError) as exc:
        raise ValueError("Malformed PCM container") from exc
    samples = array.array("h")
    samples.frombytes(raw)
    if sys.byteorder != "little":
        samples.byteswap()
    return rate, samples, digest(raw)


def features(samples, rate, threshold):
    size = max(1, rate // 50)
    energies = []
    for start in range(0, len(samples), size):
        frame = samples[start : start + size]
        energies.append(math.sqrt(sum((x / 32768) ** 2 for x in frame) / len(frame)))
    rms = math.sqrt(sum((x / 32768) ** 2 for x in samples) / len(samples))
    crossings = sum((a < 0) != (b < 0) for a, b in zip(samples, samples[1:], strict=False))
    clipped = sum(abs(x) >= 32767 for x in samples)
    return {
        "rms": round(rms, 12),
        "zero_crossing_rate": round(crossings / max(1, len(samples) - 1), 12),
        "clipped_fraction": round(clipped / len(samples), 12),
        "silent_frame_fraction": round(sum(e < threshold for e in energies) / len(energies), 12),
        "frames": len(energies),
    }


@precision
def analyze(request):
    obj(request, ["wav_path", "segments"], ["silence_rms", "baselines"])
    rate, samples, source = audio(request["wav_path"])
    threshold = float(num(request.get("silence_rms", "0.01"), minimum=0, maximum=1))
    baselines = request.get("baselines", {})
    obj(baselines, [], baselines)
    for speaker, baseline in baselines.items():
        text(speaker)
        obj(baseline, ["rms", "zero_crossing_rate"])
        for value in baseline.values():
            num(value, minimum=0, maximum=1)
    output = []
    last = 0
    for segment in rows(request["segments"], maximum=1000):
        obj(segment, ["speaker", "start_ms", "end_ms"], ["text"])
        speaker = text(segment["speaker"])
        start = integer(segment["start_ms"], 0, 300000)
        end = integer(segment["end_ms"], 1, 300000)
        if start < last or end <= start or end * rate > len(samples) * 1000:
            raise ValueError("Nonoverlapping ordered segments within recording required")
        first, final = start * rate // 1000, end * rate // 1000
        if final <= first:
            raise ValueError("Empty sample segment")
        measured = features(samples[first:final], rate, threshold)
        baseline = baselines.get(speaker)
        delta = (
            None
            if baseline is None
            else {
                k: round(measured[k] - float(num(baseline[k])), 12)
                for k in ("rms", "zero_crossing_rate")
            }
        )
        linguistic = None
        if "text" in segment:
            content = text(segment["text"], 10000).lower()
            words = content.split()
            linguistic = {
                "word_count": len(words),
                "hesitation_tokens": sum(w.strip(".,!?") in {"um", "uh", "erm"} for w in words),
                "words_per_second": round(len(words) / ((end - start) / 1000), 6),
            }
        output.append(
            {
                "speaker": speaker,
                "start_ms": start,
                "end_ms": end,
                "sample_start": first,
                "sample_end": final,
                "features": measured,
                "same_speaker_baseline_delta": delta,
                "linguistic": linguistic,
                "citation": {
                    "pcm_sha256": source,
                    "sample_rate": rate,
                    "start_ms": start,
                    "end_ms": end,
                },
            }
        )
        last = end
    return {
        "segments": output,
        "sample_rate": rate,
        "duration_ms": len(samples) * 1000 / rate,
        "measurement_only": True,
        "validity": "No validated stress labels or classifier. Microphone gain, clipping, noise, language and speaker identity confound interpretation; baseline deltas are descriptive.",
    }
