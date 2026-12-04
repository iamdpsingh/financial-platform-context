import json
import os
from pathlib import Path


def prepare(root):
    for name in [
        "MACRO_ROOT",
        "POLICY_ROOT",
        "NEWS_ROOT",
        "GEOPOLITICAL_ROOT",
        "REGULATORY_ROOT",
        "GRAPH_ROOT",
        "ACCOUNTABILITY_ROOT",
    ]:
        os.environ[name] = str(root / name)
    return json.loads((Path(__file__).resolve().parents[1] / "examples/request.json").read_text())
