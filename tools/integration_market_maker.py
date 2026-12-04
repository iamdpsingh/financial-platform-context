# ruff: noqa: S101 — this is an integration verification script
"""Actual 79 policy → 59 admission → 48 paper fill → 50 reconciliation handoff."""

import json
import os
import subprocess
import tempfile
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path


def main():
    components = Path(__file__).resolve().parents[1] / "components"
    slugs = {
        79: "rl-based-market-maker",
        59: "automated-risk-enforcement",
        48: "paper-trading-engine",
        50: "trade-reconciliation-system",
    }
    with tempfile.TemporaryDirectory(prefix="rl-market-making-handoff-") as directory:
        root = Path(directory)
        env = {
            **os.environ,
            "ENFORCEMENT_ROOT": str(root / "risk"),
            "PAPER_ROOT": str(root / "paper"),
        }
        count = 0

        def call(identity, body):
            nonlocal count
            count += 1
            path = root / f"request-{count}.json"
            path.write_text(json.dumps(body))
            executable = components / slugs[identity] / ".venv/bin" / slugs[identity]
            result = subprocess.run(  # noqa: S603 — fixed installed component CLI, no shell
                [str(executable), "run", "--file", str(path)],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            assert result.returncode == 0, result.stderr + result.stdout
            return json.loads(result.stdout)["result"]

        def at():
            return datetime.now(UTC).isoformat()

        artifact = call(79, {"action": "train", "episodes": 400})
        evaluated = call(
            79,
            {
                "action": "evaluate",
                "artifact": artifact,
                "evaluation_seeds": [700000, 700001],
                "trace": True,
            },
        )
        decision = next(
            event
            for event in evaluated["first_episode"]["trace"]
            if any(f["side"] == "buy" for f in event["fills"])
        )
        fill_preview = next(f for f in decision["fills"] if f["side"] == "buy")
        # Explicit adapter convention: one simulator tick is USD 0.01; one lot is one unit.
        price = str(Decimal(fill_preview["price_ticks"]) / 100)
        rules = json.loads((components / slugs[59] / "examples/request.json").read_text())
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
                "id": "config",
                "cash": "10000",
                "fee_bps": "0",
                "slippage_bps": "0",
                "latency_ms": 0,
            },
        )
        observed = at()
        order = {
            "order_id": "learned-quote-1",
            "symbol": "SYN",
            "side": "buy",
            "quantity": "1",
            "quote": {"price": price, "timestamp": observed, "available_at": observed},
            "route": "simulation",
        }
        approved = call(59, {"action": "reserve", "id": "reserve", "order": order})["result"]
        assert approved["approved"]
        call(
            48,
            {
                "action": "submit",
                "id": "submit",
                "order": {
                    "id": order["order_id"],
                    "symbol": "SYN",
                    "side": "buy",
                    "quantity": 1,
                    "limit_price": price,
                    "route": "simulation",
                },
            },
        )
        observed = at()
        result = call(
            48,
            {
                "action": "tick",
                "id": "tick",
                "quote": {
                    "symbol": "SYN",
                    "bid": str(Decimal(price) - Decimal("0.01")),
                    "ask": price,
                    "bid_size": 1,
                    "ask_size": 1,
                    "timestamp": observed,
                    "available_at": observed,
                },
            },
        )["result"]
        fill = result["fills"][0]
        assert Decimal(fill["price"]) == Decimal(price)
        normalized = {
            "execution_id": fill["id"],
            "order_id": fill["order_id"],
            "symbol": "SYN",
            "currency": "USD",
            "side": "buy",
            "quantity": "1",
            "price": fill["price"],
            "fee": fill["fee"],
        }
        assert call(50, {"internal": [normalized], "external": [normalized], "tolerance": "0"})[
            "reconciled"
        ]
        assert Decimal(result["cash"]) + Decimal(price) == Decimal("10000")
        call(
            59,
            {
                "action": "settle",
                "id": "settle",
                "order_id": order["order_id"],
                "remaining_quantity": "0",
                "risk": {
                    "equity": "10000",
                    "peak_equity": "10000",
                    "positions": [{"symbol": "SYN", "quantity": "1", "mark": price}],
                    "timestamp": at(),
                },
            },
        )
        call(59, {"action": "kill", "id": "kill", "reason": "synthetic integration denial"})
        order["order_id"] = "blocked-quote"
        assert not call(59, {"action": "reserve", "id": "blocked", "order": order})["result"][
            "approved"
        ]
        print(
            "PASS: actual 79 learned-decision → 59 risk → 48 paper → 50 reconciliation; kill denies next quote"
        )
        print(
            "LIMIT: synthetic adapter/unit binding only; this does not replicate queue fills or validate learned profitability"
        )


if __name__ == "__main__":
    main()
