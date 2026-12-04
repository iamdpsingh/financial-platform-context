import json
import sys

import pytest

from platform_deep_hedging.cli import main, pairs, run
from platform_deep_hedging.market import digest


def test_instantiable_actions():
    model = run(
        {
            "action": "train",
            "config": {"steps": 4, "hidden": 4},
            "epochs": 2,
            "batch_size": 8,
            "final_seed_sha256": digest([3000000, 3000001]),
            "final_path_count": 8,
        }
    )
    assert run(
        {
            "action": "evaluate",
            "artifact": model,
            "evaluation_seeds": [3000000, 3000001],
            "count": 8,
        }
    )["training_disabled"]
    assert (
        run({"action": "assess", "artifact": model, "final_seeds": [3000000, 3000001], "count": 8})[
            "quality_gate"
        ]["live_routing_allowed"]
        is False
    )
    dataset = {
        "source": {"id": "original", "kind": "synthetic", "rights": "MIT"},
        "partition": "test",
        "times": [0, 0.0625, 0.125, 0.1875, 0.25],
        "path_ids": ["a", "b"],
        "paths": [[100, 101, 102, 103, 104], [100, 99, 98, 97, 96]],
    }
    assert run({"action": "evaluate_paths", "artifact": model, "dataset": dataset})[
        "training_disabled"
    ]


@pytest.mark.parametrize(
    "body",
    [
        [],
        {},
        {"action": "train", "extra": 1},
        {"action": "evaluate", "extra": 1},
        {"action": "assess", "extra": 1},
        {"action": "evaluate_paths", "extra": 1},
    ],
)
def test_reject_unknown_fields(body):
    with pytest.raises(ValueError):
        run(body)


def test_duplicate_keys():
    with pytest.raises(ValueError):
        pairs([("x", 1), ("x", 2)])


@pytest.mark.parametrize(
    "raw",
    [
        b"{",
        b'{"action":"train","action":"trade"}',
        b'{"x":Infinity}',
        b'"secret-canary"',
        b'{"action":"evaluate"}',
        b"[" * 3000 + b"0" + b"]" * 3000,
        b"\xff",
        b"x" * 2097153,
    ],
)
def test_input_bounds_and_redaction(tmp_path, monkeypatch, capsys, raw):
    p = tmp_path / "input.json"
    p.write_bytes(raw)
    monkeypatch.setattr(sys, "argv", ["deep-hedging-for-options", "run", "--file", str(p)])
    assert main() == 2
    response = capsys.readouterr().out
    assert json.loads(response)["status"] == "error" and "secret-canary" not in response


def test_missing_file_and_success(tmp_path, monkeypatch, capsys):
    p = tmp_path / "input.json"
    monkeypatch.setattr(sys, "argv", ["deep-hedging-for-options", "run", "--file", str(p)])
    assert main() == 2
    capsys.readouterr()
    p.write_text(
        json.dumps(
            {"action": "train", "config": {"steps": 4, "hidden": 4}, "epochs": 2, "batch_size": 8}
        )
    )
    assert main() == 0
    value = json.loads(capsys.readouterr().out)
    assert value["component_id"] == 80 and value["result"]["training_transitions"] == 64
