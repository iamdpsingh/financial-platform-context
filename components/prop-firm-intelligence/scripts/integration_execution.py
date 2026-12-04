"""Actual sixty-component verification, including a conserved simulated trade lifecycle."""

import argparse
import json
import os
import subprocess
import tempfile
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[2])
    workspace = parser.parse_args().workspace.resolve()
    own = Path(__file__).resolve().parents[1]
    new = [
        "bull-vs-bear-ai-debate",
        "financial-research-report-generator",
        "limit-order-book",
        "stock-exchange-matching-engine",
        "market-data-distribution",
        "market-microstructure-analytics",
        "order-management-system",
        "transaction-cost-simulator",
        "historical-market-replay",
        "backtesting-engine",
        "portfolio-management-system",
        "trade-reconciliation-system",
        "monte-carlo-simulation",
        "portfolio-exposure-intelligence",
        "financial-risk-management",
        "portfolio-optimization-engine",
        "capital-and-margin-management",
        "performance-attribution",
        "automated-risk-enforcement",
        "prop-firm-intelligence",
    ]
    projects = {s: own if s == "prop-firm-intelligence" else workspace / s for s in new}
    prior = workspace / "prediction-accountability-system"
    previous = subprocess.run(  # noqa: S603 — trusted pinned sibling script
        [
            str(prior / ".venv/bin/python"),
            str(prior / "scripts/integration_intelligence.py"),
            "--workspace",
            str(workspace),
        ],
        capture_output=True,
        text=True,
        timeout=240,
    )  # noqa: S603 — pinned trusted sibling verification, no shell
    assert previous.returncode == 0 and "PASS:" in previous.stdout, previous.stderr
    with tempfile.TemporaryDirectory(prefix="sixty-component-execution-") as directory:
        root = Path(directory)
        env = {
            **os.environ,
            **{
                name: str(root / name)
                for name in [
                    "BOOK_ROOT",
                    "MATCHING_ROOT",
                    "FEED_ROOT",
                    "OMS_ROOT",
                    "REPLAY_ROOT",
                    "PORTFOLIO_ROOT",
                    "ENFORCEMENT_ROOT",
                ]
            },
        }

        def fixture(slug):
            return json.loads((projects[slug] / "examples/request.json").read_text())

        def call(slug, value, expected=0, overrides=None):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — trusted installed sibling CLI, no shell
                [str(projects[slug] / ".venv/bin" / slug), "run", "--file", str(path)],
                env={**env, **(overrides or {})},
                capture_output=True,
                text=True,
                timeout=60,
            )  # noqa: S603 — trusted installed sibling CLI, explicit simulation input
            assert result.returncode == expected, f"{slug}: {result.stderr}"
            if expected:
                return None
            response = json.loads(result.stdout)
            assert response["contract"] == "local-analysis-v1"
            return response["result"]

        book = "limit-order-book"
        matching = "stock-exchange-matching-engine"
        feed = "market-data-distribution"
        oms = "order-management-system"
        cost = "transaction-cost-simulator"
        portfolio = "portfolio-management-system"
        risk = "automated-risk-enforcement"
        call(book, fixture(book))
        makers = [
            {
                "order_id": "ask",
                "owner": "seller",
                "side": "sell",
                "price_ticks": 100,
                "quantity_lots": 5,
            },
            {
                "order_id": "bid",
                "owner": "other",
                "side": "buy",
                "price_ticks": 99,
                "quantity_lots": 4,
            },
        ]
        for order in makers:
            call(book, {"id": "new" + order["order_id"], "action": "new", "order": order})
        before = call(book, {"action": "snapshot"})
        call(matching, fixture(matching))
        for order in sorted(before["state"]["orders"].values(), key=lambda o: o["priority"]):
            call(
                matching,
                {
                    "id": "seed" + order["order_id"],
                    "action": "submit",
                    "order": {
                        k: order[k]
                        for k in ["order_id", "owner", "side", "price_ticks", "quantity_lots"]
                    },
                },
            )
        level_changes = [
            {"side": side, **level} for side, levels in before["levels"].items() for level in levels
        ]
        call(
            feed,
            {
                "id": "snapshot",
                "action": "reset",
                "epoch": "simulation-1",
                "sequence": 0,
                "changes": level_changes,
            },
        )
        call(risk, fixture(risk))
        call(risk, {"id": "health", "action": "health", "connected": True})
        now = datetime.now(UTC).isoformat()
        call(
            risk,
            {
                "id": "risk",
                "action": "risk_update",
                "risk": {
                    "equity": "1000",
                    "peak_equity": "1000",
                    "positions": [],
                    "timestamp": now,
                },
            },
        )
        reservation = {
            "id": "reserve",
            "action": "reserve",
            "order": {
                "order_id": "buy",
                "symbol": "SYN",
                "side": "buy",
                "quantity": "3",
                "quote": {"price": "100", "timestamp": now, "available_at": now},
                "route": "simulation",
            },
        }
        assert call(risk, reservation)["result"]["approved"]
        margin = "capital-and-margin-management"
        m = fixture(margin)
        m.update(
            equity="1000",
            positions=[{"id": "SYN", "base_notional": "300"}],
            collateral=[{"id": "cash", "kind": "cash", "base_value": "1000"}],
        )
        assert call(margin, m)["new_risk_allowed"]
        o = fixture(oms)
        o["order"].update(order_id="buy", quantity_lots=3)
        call(oms, o)
        for action in ["submit", "ack"]:
            call(oms, {"id": action, "action": action, "order_id": "buy"})
        incoming = {
            "id": "buy",
            "action": "submit",
            "order": {
                "order_id": "buy",
                "owner": "buyer",
                "side": "buy",
                "price_ticks": 101,
                "quantity_lots": 3,
            },
        }
        matched = call(matching, incoming)["result"]
        trade = matched["trades"][0]
        assert (
            trade["price_ticks"] == 100
            and trade["quantity_lots"] == 3
            and call(matching, incoming)["duplicate"]
        )
        call(
            oms,
            {
                "id": "fill:T1",
                "action": "fill",
                "order_id": "buy",
                "execution": {
                    "execution_id": trade["execution_id"],
                    "quantity_lots": trade["quantity_lots"],
                    "price_ticks": trade["price_ticks"],
                },
            },
        )
        assert call(oms, {"action": "snapshot"})["state"]["orders"]["buy"]["state"] == "filled"
        mirror = {"id": "mirror:T1", "action": "reduce", "order_id": "ask", "remaining_lots": 2}
        call(book, mirror)
        assert call(book, mirror)["duplicate"]
        after = call(book, {"action": "snapshot"})
        assert after["levels"] == call(matching, {"action": "snapshot"})["levels"]
        replay = "historical-market-replay"
        tape = [
            {
                "id": "fill:T1",
                "timestamp": "2026-01-01T00:00:01Z",
                "source": "simulation",
                "sequence": 1,
                "payload": trade,
            },
            {
                "id": "book:T1",
                "timestamp": "2026-01-01T00:00:02Z",
                "source": "simulation",
                "sequence": 2,
                "payload": {"side": "asks", "price_ticks": 100, "quantity_lots": 2},
            },
        ]
        call(replay, {"id": "load", "action": "load", "events": tape, "speed": "2"})
        first = {"id": "first", "action": "next", "count": 1}
        assert call(replay, first)["result"]["events"][0]["payload"] == trade
        assert call(replay, first)["duplicate"]
        second = call(replay, {"id": "second", "action": "next", "count": 10})["result"]
        assert second["finished"]
        delta = second["events"][0]["payload"]
        call(
            feed,
            {
                "id": "publish:T1",
                "action": "publish",
                "epoch": "simulation-1",
                "sequence": 1,
                "changes": [delta],
            },
        )
        assert call(feed, {"action": "snapshot"})["levels"] == after["levels"]
        assert call(feed, {"action": "poll", "epoch": "old", "after_sequence": 0})[
            "resync_required"
        ]
        micro = "market-microstructure-analytics"
        micro_request = fixture(micro)
        micro_request.update(
            bids=after["levels"]["bids"],
            asks=after["levels"]["asks"],
            executions=[
                {"id": "T1", "side": "buy", "price": "100", "quantity": "3", "arrival_mid": "99.5"}
            ],
        )
        assert call(micro, micro_request)["spread"] == "1"
        buyer_env = {"PORTFOLIO_ROOT": str(root / "buyer")}
        seller_env = {"PORTFOLIO_ROOT": str(root / "seller")}
        for account in [buyer_env, seller_env]:
            call(portfolio, fixture(portfolio), overrides=account)

        def fill(identity, side, quantity, price, fee):
            return {
                "execution_id": identity,
                "symbol": "SYN",
                "currency": "USD",
                "side": side,
                "quantity": str(quantity),
                "price": str(price),
                "fee": str(fee),
                "timestamp": "2026-01-01T00:00:00Z",
            }

        call(
            portfolio,
            {"id": "inventory", "action": "fill", "fill": fill("seed", "buy", 5, 100, 0)},
            overrides=seller_env,
        )
        normalized = []
        fees = Decimal("0")
        for side, account in [("buy", buyer_env), ("sell", seller_env)]:
            assumption = fixture(cost)
            assumption.update(
                side=side,
                quantity="3",
                reference_price="100",
                half_spread="0",
                slippage_bps="0",
                impact_bps="0",
                quote_basis="executable",
            )
            priced = call(cost, assumption)
            fees += Decimal(priced["commission"])
            raw_price = Decimal(priced["execution_price"])
            raw_fee = Decimal(priced["commission"])
            # Explicit adapter units: integer price ticks and USD cents, with no lost value.
            assert raw_price == raw_price.quantize(Decimal("1")) and raw_fee == raw_fee.quantize(
                Decimal(".01")
            )
            f = fill(
                "T1",
                side,
                3,
                str(raw_price.quantize(Decimal("1"))),
                str(raw_fee.quantize(Decimal(".01"))),
            )
            command = {"id": "post:T1", "action": "fill", "fill": f}
            call(portfolio, command, overrides=account)
            assert call(portfolio, command, overrides=account)["duplicate"]
            normalized.append(
                {k: v for k, v in f.items() if k != "timestamp"}
                | {"order_id": trade["buy_order_id"] if side == "buy" else trade["sell_order_id"]}
            )
        buyer = call(portfolio, {"action": "snapshot"}, overrides=buyer_env)["state"]
        seller = call(portfolio, {"action": "snapshot"}, overrides=seller_env)["state"]
        assert (
            Decimal(buyer["positions"]["SYN"]["quantity"])
            + Decimal(seller["positions"]["SYN"]["quantity"])
            == 5
        )
        assert Decimal(buyer["cash"]["USD"]) + Decimal(seller["cash"]["USD"]) + fees == 1500
        reconciliation = "trade-reconciliation-system"
        reconciled = call(
            reconciliation,
            {"internal": [normalized[0]], "external": [normalized[0]], "tolerance": "0"},
        )
        assert reconciled["reconciled"]
        broken = {**normalized[0], "price": "101"}
        assert not call(
            reconciliation, {"internal": [normalized[0]], "external": [broken], "tolerance": "0"}
        )["reconciled"]
        marks = [
            {
                "symbol": "SYN",
                "price": "100",
                "timestamp": now,
                "available_at": now,
                "citation": "actual synthetic execution price T1",
            }
        ]
        valuation = call(
            portfolio,
            {
                "action": "value",
                "base_currency": "USD",
                "known_at": datetime.now(UTC).isoformat(),
                "max_age_seconds": 60,
                "fx": {"USD": "1"},
                "marks": marks,
            },
            overrides=buyer_env,
        )
        nav = Decimal(valuation["equity"])
        assert nav == Decimal("999.97")
        call(
            risk,
            {
                "id": "settle:T1",
                "action": "settle",
                "order_id": "buy",
                "remaining_quantity": "0",
                "risk": {
                    "equity": str(nav),
                    "peak_equity": "1000",
                    "positions": [{"symbol": "SYN", "quantity": "3", "mark": "100"}],
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            },
        )
        call(risk, {"id": "kill", "action": "kill", "reason": "integration stop"})
        denied = {
            **reservation,
            "id": "denied",
            "order": {**reservation["order"], "order_id": "later"},
        }
        assert not call(risk, denied)["result"]["approved"]
        exposure = "portfolio-exposure-intelligence"
        p = fixture(exposure)
        p.update(
            nav=str(nav),
            positions=[
                {
                    "id": "SYN",
                    "kind": "equity",
                    "base_value": "300",
                    "base_delta_exposure": "300",
                    "country": "US",
                    "sector": "synthetic",
                    "currency": "USD",
                    "lookthrough": [],
                },
                {
                    "id": "cash",
                    "kind": "cash",
                    "base_value": buyer["cash"]["USD"],
                    "base_delta_exposure": buyer["cash"]["USD"],
                    "country": "US",
                    "sector": "cash",
                    "currency": "USD",
                    "lookthrough": [],
                },
            ],
        )
        assert Decimal(call(exposure, p)["market_value_residual_to_nav"]) == 0
        riskmetrics = "financial-risk-management"
        assert Decimal(call(riskmetrics, fixture(riskmetrics))["expected_shortfall"]) == 40
        mc = "monte-carlo-simulation"
        simulation = call(mc, fixture(mc))
        assert simulation == call(mc, fixture(mc))
        optimizer = "portfolio-optimization-engine"
        assert abs(call(optimizer, fixture(optimizer))["weights"]["A"] - 9 / 13) < 1e-6
        backtest = "backtesting-engine"
        assert call(backtest, fixture(backtest))["final_equity"] == "1045"
        attribution = "performance-attribution"
        assert abs(Decimal(call(attribution, fixture(attribution))["linking_residual"])) < Decimal(
            "1e-40"
        )
        debate = "bull-vs-bear-ai-debate"
        d = fixture(debate)
        d.update(bull="auto", bear="auto")
        assert (
            call(debate, d)["evidence_access"]["bull"] == call(debate, d)["evidence_access"]["bear"]
        )
        report = "financial-research-report-generator"
        r = fixture(report)
        r["facts"] = [
            {
                "id": "equity",
                "label": "Equity",
                "kind": "numeric",
                "value": str(nav),
                "unit": "USD",
                "available_at": now,
                "citation": "portfolio snapshot with actual execution T1",
                "source_text": json.dumps(valuation, sort_keys=True),
            },
            {
                "id": "initial",
                "label": "Initial cash",
                "kind": "numeric",
                "value": "1000",
                "unit": "USD",
                "available_at": now,
                "citation": "synthetic opening deposit",
                "source_text": "Initial cash 1000 USD.",
            },
        ]
        r["calculations"] = [
            {"id": "pnl", "operation": "difference", "inputs": ["equity", "initial"], "unit": "USD"}
        ]
        r["known_at"] = datetime.now(UTC).isoformat()
        generated = call(report, r)
        assert (
            Decimal(generated["calculated_facts"]["pnl"]["value"]) == Decimal("-.03")
            and call(report, r)["sha256"] == generated["sha256"]
        )
        prop = "prop-firm-intelligence"
        assert call(prop, fixture(prop))["profit_target_achieved"]
    print(
        "PASS: sixty actual components; conserved simulation risk/margin → OMS → price-time matching → mirrored book → replay/feed → microstructure → exact portfolio/fees → reconciliation/exposure/report, deterministic backtest/Monte Carlo/optimization/attribution/challenge checks and prior forty-component workflow passed. Source role baselines and synthetic models only; no live routing, empirical profitability, current firm rules or distributed exactly-once claim."
    )


if __name__ == "__main__":
    main()
