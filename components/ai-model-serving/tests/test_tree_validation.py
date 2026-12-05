"""Reject malformed executable traversal graphs before registration or inference."""

import copy

import pytest
from pydantic import ValidationError

from platform_models.service import InputError, Registry
from platform_models.serving_v2 import RegistryV2, _eval_tree


def tree():
    return {
        "feature": [0, -1, -1],
        "threshold": [0.0, -2.0, -2.0],
        "children_left": [1, -1, -1],
        "children_right": [2, -1, -1],
        "value": [0.0, -1.0, 2.0],
    }


@pytest.mark.parametrize(
    "field,value",
    [
        ("feature", []),
        ("value", [0]),
        ("threshold", "bad"),
        ("threshold", [float("nan"), 0, 0]),
        ("value", [float("inf"), 0, 0]),
        ("feature", [True, -1, -1]),
        ("feature", [1, -1, -1]),
        ("children_left", [0, -1, -1]),
        ("children_left", [3, -1, -1]),
        ("children_left", [-1, -1, -1]),
        ("children_left", [2, -1, -1]),
        ("children_right", [1.0, -1, -1]),
        ("children_right", [-1, -1, -1]),
    ],
)
def test_invalid_tree_cannot_be_registered(tmp_path, field, value):
    bad = tree()
    bad[field] = value
    artifact = {
        "name": "bad",
        "version": "v2.0",
        "framework": "tree_ensemble",
        "task": "regression",
        "features": [{"name": "x", "minimum": -5, "maximum": 5, "mean": 0, "scale": 1}],
        "weights_payload": {"trees": [bad]},
        "training_digest": "0" * 64,
    }
    registry = RegistryV2(Registry(tmp_path / "models"))
    with pytest.raises(ValidationError):
        registry.register_v2(artifact)
    with registry.registry.db.transaction() as conn:
        assert conn.execute("SELECT COUNT(*) FROM models_v2").fetchone()[0] == 0


def test_valid_tree_and_traversal_guard():
    good = tree()
    assert _eval_tree(good, [-1]) == -1
    assert _eval_tree(good, [1]) == 2
    cyclic = copy.deepcopy(good)
    cyclic["children_left"][0] = 0
    with pytest.raises(InputError, match="node bound"):
        _eval_tree(cyclic, [-1])
