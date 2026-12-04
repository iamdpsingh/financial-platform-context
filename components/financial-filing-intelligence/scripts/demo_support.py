import array
import json
import os
import wave
from pathlib import Path


def prepare(root):
    project = Path(__file__).resolve().parents[1]
    request = json.loads((project / "examples/request.json").read_text())
    for name in ["FILING_ROOT", "INSIDER_ROOT", "HOLDING_ROOT"]:
        os.environ[name] = str(root / name)
    if "wav_path" in request:
        path = root / "synthetic.wav"
        with wave.open(str(path), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(8000)
            out.writeframes(
                array.array(
                    "h", [8192 if (i // 10) % 2 == 0 else -8192 for i in range(8000)]
                ).tobytes()
            )
        request["wav_path"] = str(path)
    return request
