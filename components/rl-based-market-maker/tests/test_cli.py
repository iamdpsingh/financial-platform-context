import json
import sys

import pytest

from platform_market_maker.cli import main, pairs, run


def test_training_and_evaluation_requests():
    artifact = run(
        {
            "action": "train",
            "config": {"horizon": 5},
            "episodes": 3,
            "seed": 1,
            "validation_seeds": [100, 101],
        }
    )
    result = run({"action": "evaluate", "artifact": artifact, "evaluation_seeds": [200, 201]})
    assert result["training_disabled"]


@pytest.mark.parametrize(
    "body",
    [
        [],
        {},
        {"action": "live"},
        {"action": "train", "extra": 1},
        {"action": "evaluate", "extra": 1},
    ],
)
def test_invalid_requests(body):
    with pytest.raises(ValueError):
        run(body)


def test_duplicate_pairs():
    with pytest.raises(ValueError):
        pairs([("a", 1), ("a", 2)])


@pytest.mark.parametrize(
    "content",
    [
        "{",
        '{"action":"train","action":"live"}',
        '{"value":NaN}',
        '"secret-canary"',
        '{"action":"evaluate"}',
        "x" * 1048577,
    ],
)
def test_invalid_file_redacted(tmp_path, monkeypatch, capsys, content):
    p = tmp_path / "input.json"
    p.write_text(content)
    monkeypatch.setattr(sys, "argv", ["rl-based-market-maker", "run", "--file", str(p)])
    assert main() == 2
    value = capsys.readouterr().out
    assert json.loads(value)["status"] == "error" and "secret-canary" not in value


def test_missing_file(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(
        sys, "argv", ["rl-based-market-maker", "run", "--file", str(tmp_path / "absent")]
    )
    assert main() == 2 and json.loads(capsys.readouterr().out)["status"] == "error"


def test_success_cli(tmp_path, monkeypatch, capsys):
    p = tmp_path / "input.json"
    p.write_text(json.dumps({"action": "train", "config": {"horizon": 5}, "episodes": 2}))
    monkeypatch.setattr(sys, "argv", ["rl-based-market-maker", "run", "--file", str(p)])
    assert main() == 0
    value = json.loads(capsys.readouterr().out)
    assert value["component_id"] == 79 and value["result"]["algorithm"] == "tabular-q"
