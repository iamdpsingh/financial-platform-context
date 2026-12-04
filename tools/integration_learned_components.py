# ruff: noqa: S101 — actual integration verification, not production authorization logic
"""Actual 61→79 replay and 80→28/59/48/50 neural-hedge contract checks."""

import json
import os
import subprocess
import tempfile
from datetime import UTC, datetime
from decimal import ROUND_DOWN, Decimal
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    components = root / "components"
    slugs = {
        61: "historical-market-replay",
        79: "rl-based-market-maker",
        80: "deep-hedging-for-options",
        28: "derivatives-analytics",
        59: "automated-risk-enforcement",
        48: "paper-trading-engine",
        50: "trade-reconciliation-system",
    }
    with tempfile.TemporaryDirectory(prefix="learned-components-integration-") as directory:
        state = Path(directory)
        env = {
            **os.environ,
            "REPLAY_ROOT": str(state / "replay"),
            "ENFORCEMENT_ROOT": str(state / "risk"),
            "PAPER_ROOT": str(state / "paper"),
        }
        counter = 0

        def call(identity, body, expected=0):
            nonlocal counter
            counter += 1
            path = state / f"request-{counter}.json"
            path.write_text(json.dumps(body))
            binary = components / slugs[identity] / ".venv/bin" / slugs[identity]
            process = subprocess.run(  # noqa: S603 — fixed installed component CLI, no shell
                [str(binary), "run", "--file", str(path)],
                env=env,
                capture_output=True,
                text=True,
                timeout=45,
            )
            assert process.returncode == expected, process.stderr + process.stdout
            return json.loads(process.stdout)["result"] if expected == 0 else None

        def at():
            return datetime.now(UTC).isoformat()

        dataset = json.loads((components / slugs[79] / "examples/replay.json").read_text())
        tape = [
            {
                "id": f"event-{i}",
                "timestamp": row["available_at"],
                "source": "ORIGINAL-SYN",
                "sequence": i + 1,
                "payload": row,
            }
            for i, row in enumerate(dataset["events"])
        ]
        call(61, {"action": "load", "id": "load", "events": tape, "speed": "2"})
        batch = call(61, {"action": "next", "id": "next", "count": len(tape)})["result"]
        assert batch["finished"] and batch["next_cursor"] == len(tape)
        dataset["events"] = [event["payload"] for event in batch["events"]]
        selected = json.loads((components / slugs[79] / "docs/selected-policy.json").read_text())
        replay = call(
            79,
            {
                "action": "replay",
                "artifact": selected["selected_artifact"],
                "dataset": dataset,
                "latency_events": 1,
                "trace": True,
            },
        )
        assert replay["training_disabled"] and replay["partition"] == "test"
        assert all(policy["inventory"] == 0 for policy in replay["policies"].values())
        observed = at()
        quoted = call(
            79,
            {
                "action": "quote",
                "artifact": selected["selected_artifact"],
                "observation": {
                    "bid": 999,
                    "ask": 1001,
                    "previous_mid": 1000,
                    "inventory": 0,
                    "cash_ticks": 100000,
                    "step": 0,
                    "risk_stopped": False,
                    "observed_at": observed,
                    "available_at": observed,
                    "decision_at": observed,
                },
            },
        )
        assert not quoted["live_routing_allowed"] and all(
            q["route"] == "simulation" for q in quoted["quotes"]
        )

        # Frozen commitments must reject another seed set without executing a new quality experiment.
        call(79, {"action": "assess", "selection": selected, "final_seeds": [1, 2]}, 2)
        model = call(
            80,
            {
                "action": "train",
                "config": {"steps": 8, "hidden": 6},
                "epochs": 30,
                "batch_size": 32,
            },
        )
        data = {
            "source": {
                "id": "original-hedge-fixture",
                "kind": "synthetic",
                "rights": "MIT original fixture",
            },
            "partition": "test",
            "times": [i * 0.25 / 8 for i in range(9)],
            "path_ids": ["up", "down"],
            "paths": [[100 + i for i in range(9)], [100 - i for i in range(9)]],
        }
        result = call(
            80, {"action": "evaluate_paths", "artifact": model, "dataset": data, "trace": True}
        )
        assert result["training_disabled"] and result["policies"]["learned"]["risk_violations"] == 0
        call(80, {"action": "assess", "artifact": model, "final_seeds": [1, 2]}, 2)
        reference = call(
            28,
            {
                "action": "price",
                "option": {
                    "spot": "100",
                    "strike": "100",
                    "years": ".25",
                    "rate": ".02",
                    "dividend_yield": "0",
                    "volatility": ".2",
                    "kind": "call",
                },
            },
        )
        assert abs(result["trace"][0]["cash_before"] - reference["price"]) < 1e-10
        observed = at()
        inferred = call(
            80,
            {
                "action": "hedge",
                "artifact": model,
                "observation": {
                    "spot": 100,
                    "remaining_years": 0.25,
                    "previous_position": 0,
                    "cash": reference["price"],
                    "risk_stopped": False,
                    "observed_at": observed,
                    "available_at": observed,
                    "decision_at": observed,
                },
            },
        )
        assert abs(inferred["target_position"] - result["trace"][0]["position"]) < 1e-12
        assert not inferred["live_routing_allowed"]
        position = inferred["target_position"]
        assert position > 0
        # Explicit lot conversion: each paper lot is 0.01 shares, valued at USD 1 at spot 100.
        lots = int((Decimal(str(position)) * 100).to_integral_value(rounding=ROUND_DOWN))
        assert lots > 0 and Decimal(lots) / 100 <= Decimal(str(position))
        rules = json.loads((components / slugs[59] / "examples/request.json").read_text())
        rules["rules"]["max_symbol_units"] = "1000"
        call(59, rules)
        call(59, {"action": "health", "id": "health", "connected": True})
        call(
            59,
            {
                "action": "risk_update",
                "id": "risk",
                "risk": {
                    "equity": "10000",
                    "peak_equity": "10000",
                    "positions": [],
                    "timestamp": at(),
                },
            },
        )
        call(
            48,
            {
                "action": "configure",
                "id": "paper",
                "cash": "10000",
                "fee_bps": "0",
                "slippage_bps": "0",
                "latency_ms": 0,
            },
        )
        observed = at()
        order = {
            "order_id": "neural-hedge",
            "symbol": "SYN-0.01SHARE",
            "side": "buy",
            "quantity": str(lots),
            "quote": {"price": "1", "timestamp": observed, "available_at": observed},
            "route": "simulation",
        }
        assert call(59, {"action": "reserve", "id": "reserve", "order": order})["result"][
            "approved"
        ]
        call(
            48,
            {
                "action": "submit",
                "id": "submit",
                "order": {
                    "id": "neural-hedge",
                    "symbol": order["symbol"],
                    "side": "buy",
                    "quantity": lots,
                    "limit_price": "1",
                    "route": "simulation",
                },
            },
        )
        observed = at()
        filled = call(
            48,
            {
                "action": "tick",
                "id": "tick",
                "quote": {
                    "symbol": order["symbol"],
                    "bid": ".99",
                    "ask": "1",
                    "bid_size": lots,
                    "ask_size": lots,
                    "timestamp": observed,
                    "available_at": observed,
                },
            },
        )["result"]
        fill = filled["fills"][0]
        assert fill["quantity"] == lots and Decimal(filled["cash"]) + lots == Decimal("10000")
        normalized = {
            "execution_id": fill["id"],
            "order_id": fill["order_id"],
            "symbol": order["symbol"],
            "currency": "USD",
            "side": "buy",
            "quantity": str(lots),
            "price": fill["price"],
            "fee": fill["fee"],
        }
        assert call(50, {"internal": [normalized], "external": [normalized], "tolerance": "0"})[
            "reconciled"
        ]
        call(
            59,
            {
                "action": "settle",
                "id": "settle",
                "order_id": "neural-hedge",
                "remaining_quantity": "0",
                "risk": {
                    "equity": "10000",
                    "peak_equity": "10000",
                    "positions": [{"symbol": order["symbol"], "quantity": str(lots), "mark": "1"}],
                    "timestamp": at(),
                },
            },
        )
        call(59, {"action": "kill", "id": "kill", "reason": "synthetic neural hedge test"})
        order["order_id"] = "denied-hedge"
        assert not call(59, {"action": "reserve", "id": "denied", "order": order})["result"][
            "approved"
        ]
        print(
            "PASS: actual 61→79 causal replay, frozen commitment denials, 80 neural policy→28 pricing→59 risk→48 paper→50 reconciliation and kill denial"
        )
        print(
            "LIMIT: supplied synthetic data, explicit centi-share/lot quantization and forced paper quotes verify contracts; no model promotion or market-performance claim"
        )


if __name__ == "__main__":
    main()
