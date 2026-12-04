import json
import os
from pathlib import Path


def prepare(root):
    os.environ["INCUBATOR_ROOT"] = str(root / "state")
    return json.loads((Path(__file__).resolve().parents[1] / "examples/request.json").read_text())
