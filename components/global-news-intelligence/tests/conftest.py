import json
from pathlib import Path

import pytest


@pytest.fixture
def example(tmp_path, monkeypatch):
    for name in [
        "MACRO_ROOT",
        "POLICY_ROOT",
        "NEWS_ROOT",
        "GEOPOLITICAL_ROOT",
        "REGULATORY_ROOT",
        "GRAPH_ROOT",
        "ACCOUNTABILITY_ROOT",
    ]:
        monkeypatch.setenv(name, str(tmp_path / name))
    return json.loads((Path(__file__).resolve().parents[1] / "examples/request.json").read_text())
