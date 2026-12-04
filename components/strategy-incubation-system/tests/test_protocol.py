import copy
from decimal import Decimal

import pytest

from platform_incubator.common import digest
from platform_incubator.protocol import artifact, decision, observations, specification


def test_safe_artifact_and_independent_decision(spec, history):
    sha = specification(spec)
    compiled = {"schema": "safe-strategy-v1", "spec": spec, "spec_sha256": sha}
    assert artifact(compiled) == digest(compiled)
    out = decision(spec, history, "2026-12-04T12:00:00Z", 0)
    assert (
        out["target_units"] == 2 and out["order"]["quantity"] == 2 and out["order"]["side"] == "buy"
    )
    assert Decimal(out["reference_mean"]) == 100 and Decimal(out["deviation"]) == Decimal(".1")
    assert decision(spec, history, "2026-12-04T12:00:00Z", 2)["order"] is None
    assert decision(spec, history[:1], "2026-12-04T12:00:00Z", 1)["status"] == "warmup"
    spec["mode"] = "reversion"
    assert decision(spec, history, "2026-12-04T12:00:00Z", 2)["order"]["side"] == "sell"
    spec["max_order_units"] = 1
    history[-1]["close"] = "90"
    assert decision(spec, history, "2026-12-04T12:00:00Z", 0)["order"]["quantity"] == 1


def test_untrusted_code_artifact_future_data_and_precision(spec, history):
    for field, value in [
        ("route", "live"),
        ("schema", "pickle"),
        ("mode", "exec"),
        ("window", 0),
        ("threshold", "NaN"),
    ]:
        bad = copy.deepcopy(spec)
        bad[field] = value
        with pytest.raises(ValueError):
            specification(bad)
    bad = copy.deepcopy(spec)
    bad["code"] = "import os"
    with pytest.raises(ValueError):
        specification(bad)
    for compiled in [
        {"schema": "unsafe", "spec": spec, "spec_sha256": specification(spec)},
        {"schema": "safe-strategy-v1", "spec": spec, "spec_sha256": "bad"},
    ]:
        with pytest.raises(ValueError):
            artifact(compiled)
    for edit in [
        lambda h: h[-1].update(close="0"),
        lambda h: h.reverse(),
        lambda h: h[-1].update(available_at="2030-01-01T00:00:00Z"),
        lambda h: h[-1].update(symbol="other"),
        lambda h: h[-1].update(available_at="2020-01-01T00:00:00Z"),
    ]:
        h = copy.deepcopy(history)
        edit(h)
        with pytest.raises(ValueError):
            observations(h, "SYN", "2026-12-04T12:00:00Z")
