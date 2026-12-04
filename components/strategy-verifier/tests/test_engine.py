import copy

import pytest

from platform_verifier.engine import analyze


def traced(example, history):
    r = copy.deepcopy(example)
    r["orders"] = [
        {
            "id": "o",
            "symbol": "SYN",
            "side": "buy",
            "quantity": 2,
            "limit_price": "120",
            "decision_at": "2026-12-04T12:00:00Z",
            "submitted_at": "2026-12-04T12:00:01Z",
            "route": "simulation",
            "position_before": 0,
            "history": history,
        }
    ]
    r["fills"] = [
        {
            "id": "f",
            "order_id": "o",
            "timestamp": "2026-12-04T12:00:02Z",
            "quantity": 2,
            "price": "110",
            "fee": ".22",
        }
    ]
    r["final_cash"] = "779.78"
    r["final_position"] = 2
    return r


def test_independent_valid_trace_and_all_seeded_accounting_faults(example, history):
    good = traced(example, history)
    out = analyze(good)
    assert out["passed"] and out["expected_cash"] == "779.78" and out["expected_position"] == 2
    mutations = [
        (lambda r: r["orders"][0].update(route="live"), "unauthorized_order:o"),
        (
            lambda r: r["orders"][0].update(submitted_at="2026-12-04T11:00:00Z"),
            "causal_order_time:o",
        ),
        (lambda r: r["orders"][0].update(quantity=1), "overfill:f"),
        (lambda r: r["fills"][0].update(price="121"), "limit_violation:f"),
        (lambda r: r["fills"][0].update(fee="0"), "fee_mismatch:f"),
        (lambda r: r["fills"].append(copy.deepcopy(r["fills"][0])), "duplicate_execution:f"),
        (lambda r: r["fills"][0].update(order_id="unknown"), "unmatched_execution:f"),
        (lambda r: r["fills"][0].update(timestamp="2026-12-04T11:00:00Z"), "execution_time_gap:f"),
        (lambda r: r["fills"][0].update(quantity=1), "incomplete_execution:o"),
        (lambda r: r.update(final_cash="780"), "ledger_mismatch"),
        (lambda r: r["orders"][0].update(position_before=1), "position_provenance:o"),
        (lambda r: r.update(initial_cash="1"), "capital_or_inventory_violation:f"),
    ]
    for edit, expected in mutations:
        r = copy.deepcopy(good)
        edit(r)
        assert expected in analyze(r)["findings"]


def test_short_sell_warmup_complete_flag_and_malformed_trace(example, history):
    r = traced(example, history)
    r["orders"][0]["history"] = history[:1]
    assert "strategy_intent_mismatch:o" in analyze(r)["findings"]
    r = traced(example, history)
    r["artifact"]["spec"]["mode"] = "reversion"
    from platform_verifier.common import digest

    r["artifact"]["spec_sha256"] = digest(r["artifact"]["spec"])
    r["initial_position"] = 2
    r["final_position"] = 0
    r["orders"][0].update(side="sell", position_before=2, limit_price="100")
    r["final_cash"] = "1219.78"
    assert analyze(r)["passed"]
    r["fills"][0]["price"] = "99"
    assert "limit_violation:f" in analyze(r)["findings"]
    r["require_complete"] = "yes"
    with pytest.raises(ValueError):
        analyze(r)
    r = traced(example, history)
    r["orders"] *= 2
    with pytest.raises(ValueError):
        analyze(r)
    r = traced(example, history)
    r["orders"][0]["side"] = "short"
    with pytest.raises(ValueError):
        analyze(r)
    r = traced(example, history)
    r["fills"][0]["price"] = "0"
    with pytest.raises(ValueError):
        analyze(r)
