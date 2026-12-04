import json
from pathlib import Path

import pytest


@pytest.fixture
def example(tmp_path, monkeypatch):
    for name in ["FILING_ROOT", "INSIDER_ROOT", "HOLDING_ROOT"]:
        monkeypatch.setenv(name, str(tmp_path / name))
    return json.loads((Path(__file__).resolve().parents[1] / "examples/request.json").read_text())
