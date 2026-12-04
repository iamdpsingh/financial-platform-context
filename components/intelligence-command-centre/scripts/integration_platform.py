"""Actual installed-CLI verification for all 78 documented local component scopes."""

import argparse
import base64
import json
import os
import secrets
import socket
import subprocess
import tempfile
import threading
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from urllib import error, request

from boundary_checks import verify_boundaries

from platform_command.common import digest
from platform_command.web import make_server


def now():
    return datetime.now(UTC).isoformat()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[2])
    workspace = parser.parse_args().workspace.resolve()
    own = Path(__file__).resolve().parents[1]
    prior = workspace / "systemic-risk-intelligence"
    previous = subprocess.run(  # noqa: S603 — fixed trusted installed sibling command, no shell
        [
            str(prior / ".venv/bin/python"),
            str(prior / "scripts/integration_stress.py"),
            "--workspace",
            str(workspace),
        ],
        capture_output=True,
        text=True,
        timeout=360,
    )  # noqa: S603 — trusted pinned sibling workflow
    assert previous.returncode == 0 and "PASS: sixty-three actual components" in previous.stdout, (
        previous.stderr
    )
    slugs = {
        67: "model-and-strategy-experimentation-lab",
        39: "strategy-registry",
        33: "strategy-scout",
        34: "strategy-designer",
        35: "strategy-analyst",
        36: "strategy-builder",
        37: "strategy-verifier",
        38: "quantitative-validator",
        45: "execution-management-system",
        48: "paper-trading-engine",
        46: "algorithmic-trading-engine",
        65: "strategy-incubation-system",
        40: "head-of-desk",
        60: "financial-digital-twin",
        78: "intelligence-command-centre",
        59: "automated-risk-enforcement",
        51: "portfolio-management-system",
        50: "trade-reconciliation-system",
        44: "order-management-system",
    }
    shorts = {
        67: "lab",
        39: "registry",
        38: "validator",
        45: "execution",
        48: "paper",
        46: "algo",
        65: "incubator",
        40: "desk",
        78: "command",
    }
    projects = {n: own if n == 78 else workspace / slug for n, slug in slugs.items()}
    with tempfile.TemporaryDirectory(prefix="seventy-eight-component-workflow-") as directory:
        root = Path(directory)
        env = {
            **os.environ,
            **{short.upper() + "_ROOT": str(root / short) for short in shorts.values()},
            "ENFORCEMENT_ROOT": str(root / "risk"),
            "PORTFOLIO_ROOT": str(root / "portfolio"),
            "OMS_ROOT": str(root / "oms"),
        }
        counter = [0]

        def fixture(n):
            return json.loads((projects[n] / "examples/request.json").read_text())

        def call(n, body, expected=0, overrides=None):
            counter[0] += 1
            path = root / f"request-{counter[0]}.json"
            path.write_text(json.dumps(body))
            process = subprocess.run(  # noqa: S603 — fixed trusted installed sibling command, no shell
                [str(projects[n] / ".venv/bin" / slugs[n]), "run", "--file", str(path)],
                env={**env, **(overrides or {})},
                capture_output=True,
                text=True,
                timeout=45,
            )  # noqa: S603 — fixed installed CLI and bounded synthetic input, no shell
            assert process.returncode == expected, f"{n}: {process.stderr}"
            if expected:
                assert "must-not-leak" not in process.stderr
                return None
            out = json.loads(process.stdout)
            assert out["contract"] == "local-analysis-v1"
            return out["result"]

        def cmd(n, action, identity, **kwargs):
            return call(n, {"action": action, "id": identity, **kwargs})

        # Trusted worker handoffs are coordinated by actual component 40 receipts.
        tasks = [
            {
                "id": "research",
                "capability": "research",
                "dependencies": [],
                "cost_limit": 5,
                "lease_seconds": 120,
                "max_attempts": 2,
            },
            {
                "id": "verify",
                "capability": "review",
                "dependencies": ["research"],
                "cost_limit": 5,
                "lease_seconds": 120,
                "max_attempts": 2,
            },
        ]
        cmd(
            40,
            "create",
            "desk-create",
            plan_id="desk",
            tasks=tasks,
            workers=[
                {"id": "researcher", "capabilities": ["research"]},
                {"id": "reviewer", "capabilities": ["review"]},
            ],
            budget=10,
            deadline=(datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        )
        claim = call(
            40,
            {"action": "claim", "id": "claim-research", "plan_id": "desk", "task_id": "research"},
            overrides={"DESK_PRINCIPAL": "researcher"},
        )["result"]
        r = fixture(33)
        r["as_of"] = now()
        for item in r["history"]:
            item["timestamp"] = item["timestamp"].replace("2026-12-01", "2026-06-01")
            item["available_at"] = item["available_at"].replace("2026-12-01", "2026-06-01")
        r["evidence"][0]["available_at"] = "2026-06-01T00:00:00Z"
        candidates = call(33, r)
        assert len(candidates["candidates"]) == 2
        duplicate = {
            **r,
            "known_fingerprints": [c["fingerprint"] for c in candidates["candidates"]],
        }
        assert call(33, duplicate)["candidates"] == []
        spec = {
            **candidates["candidates"][0]["spec"],
            "max_units": 2,
            "max_order_units": 2,
            "cost_bps": "10",
        }
        designed = call(
            34,
            {
                "hypothesis": "Original synthetic trailing-price trend under explicit costs",
                "evidence_ids": ["synthetic"],
                "spec": spec,
            },
        )
        review = fixture(35)
        review.update(
            spec=designed["spec"],
            as_of=now(),
            training_end="2026-06-30",
            validation_start="2026-07-01",
            test_start="2026-10-01",
        )
        review["evidence"][0]["available_at"] = "2026-06-01T00:00:00Z"
        assert call(35, review)["passed"]
        flawed = {**review, "trials": 20, "holdout_registered": False}
        assert not call(35, flawed)["passed"]
        built = call(36, {"action": "build", "spec": designed["spec"]})
        art = built["artifact"]
        sha = built["artifact_sha256"]
        history = r["history"]
        decision_at = now()
        intent = call(
            36,
            {
                "action": "run",
                "artifact": art,
                "history": history,
                "decision_at": decision_at,
                "position": 0,
            },
        )
        assert intent["order"]["quantity"] == 2
        a = cmd(67, "put", "put-artifact", kind="artifact", body=art)["result"]["sha256"]
        d = cmd(67, "put", "put-data", kind="dataset", body=history)["result"]["sha256"]
        experiment = {
            "action": "run",
            "id": "run-1",
            "artifact_sha256": a,
            "dataset_sha256": d,
            "decision_at": decision_at,
            "position": 0,
        }
        run = call(67, experiment)["result"]
        assert run["status"] == "succeeded" and run["result"]["order"] == intent["order"]
        assert (
            call(67, {**experiment, "id": "run-2"})["result"]["result_sha256"]
            == run["result_sha256"]
        )
        assert (
            call(67, {**experiment, "id": "failed-run", "dataset_sha256": "missing"})["result"][
                "status"
            ]
            == "failed"
        )
        call(
            40,
            {
                "action": "complete",
                "id": "research-complete",
                "plan_id": "desk",
                "task_id": "research",
                "fence": claim["fence"],
                "result": {
                    "status": "succeeded",
                    "cost": 3,
                    "artifact_sha256": sha,
                    "evidence_ids": [a, d],
                },
            },
            overrides={"DESK_PRINCIPAL": "researcher"},
        )
        cmd(39, "register", "registry-register", name="synthetic", version=1, artifact=art)
        cmd(39, "grant", "grant-reader", principal="reader", role="viewer")
        call(
            39,
            {
                "action": "register",
                "id": "unauthorized",
                "name": "bad",
                "version": 1,
                "artifact": art,
            },
            2,
            {"REGISTRY_PRINCIPAL": "reader"},
        )
        # Synthetic custodian digest released after registration; this tests mechanics, not blindness.
        observations = [
            {
                "date": f"2026-10-{i + 1:02}",
                "strategy_net_return": ".01" if i % 2 else ".02",
                "baseline_return": "0",
            }
            for i in range(20)
        ]
        # A far-future independent plan tests premature rejection without assuming
        # anything about cold SciPy import speed on a shared CI runner.
        premature_observations = [{**v, "baseline_return": ".0001"} for v in observations]
        cmd(
            38,
            "register",
            "premature-plan",
            plan_id="premature",
            strategy_sha256=sha,
            holdout_sha256=digest(premature_observations),
            holdout_available_at="2099-01-01T00:00:00Z",
            training_end="2026-09-30",
            family_size=2,
            alpha=".05",
        )
        call(
            38,
            {
                "action": "evaluate",
                "id": "premature-evaluation",
                "plan_id": "premature",
                "observations": premature_observations,
            },
            2,
        )
        available = (datetime.now(UTC) + timedelta(seconds=10)).isoformat()
        cmd(
            38,
            "register",
            "holdout-plan",
            plan_id="holdout",
            strategy_sha256=sha,
            holdout_sha256=digest(observations),
            holdout_available_at=available,
            training_end="2026-09-30",
            family_size=2,
            alpha=".05",
        )
        evaluate = {
            "action": "evaluate",
            "id": "evaluation",
            "plan_id": "holdout",
            "observations": observations,
        }
        while datetime.now(UTC) < datetime.fromisoformat(available):
            time.sleep(0.05)
        validated = call(38, evaluate)["result"]
        assert validated["passed"] and validated["family_size"] == 2
        altered = [dict(v) for v in observations]
        altered[0]["strategy_net_return"] = "1"
        call(38, {**evaluate, "id": "tampered", "observations": altered}, 2)

        # Explicit safe risk adapter: actual 59 admission, then bound assertion for 45/46.
        def initialize_risk(overrides=None):
            call(59, fixture(59), overrides=overrides)
            call(59, {"action": "health", "id": "health", "connected": True}, overrides=overrides)
            call(
                59,
                {
                    "action": "risk_update",
                    "id": "risk",
                    "risk": {
                        "equity": "1000",
                        "peak_equity": "1000",
                        "positions": [],
                        "timestamp": now(),
                    },
                },
                overrides=overrides,
            )

        def approve(order_id, overrides=None):
            at = now()
            reservation = {
                "action": "reserve",
                "id": "reserve-" + order_id,
                "order": {
                    "order_id": order_id,
                    "symbol": "SYN",
                    "side": "buy",
                    "quantity": "2",
                    "quote": {"price": "120", "timestamp": at, "available_at": at},
                    "route": "simulation",
                },
            }
            admitted = call(59, reservation, overrides=overrides)
            assert admitted["result"]["approved"]
            return {
                "approved": True,
                "order_id": order_id,
                "symbol": "SYN",
                "side": "buy",
                "quantity": 2,
                "limit_price": "120",
                "observed_at": now(),
                "expires_at": (datetime.now(UTC) + timedelta(seconds=5)).isoformat(),
                "reference": "actual component 59 revision " + str(admitted["revision"]),
            }

        initialize_risk()
        parent = fixture(45)
        parent.update(quantity=2, slices=1, parent_id="parent", start_at=now())
        cmd(
            45,
            "create",
            "create-parent",
            **{k: v for k, v in parent.items() if k not in {"action", "id"}},
        )
        risk = approve("parent:0")
        child = cmd(
            45,
            "dispatch",
            "dispatch",
            parent_id="parent",
            quote={"symbol": "SYN", "bid": "109", "ask": "110", "available_at": now()},
            risk=risk,
        )["result"]
        broker = fixture(48)
        call(48, broker)
        order = {k: child[k] for k in ["id", "symbol", "side", "quantity", "limit_price", "route"]}
        submit = {"action": "submit", "id": "submit", "order": order}
        call(48, submit)
        assert call(48, submit)["duplicate"]
        oms = fixture(44)
        oms["order"].update(order_id=order["id"], quantity_lots=2, limit_ticks=120)
        call(44, oms)
        for action in ["submit", "ack"]:
            cmd(44, action, "oms-" + action, order_id=order["id"])
        call(51, fixture(51))
        time.sleep(0.12)
        fills = []
        for index in range(2):
            at = now()
            tick = {
                "action": "tick",
                "id": "tick" + str(index),
                "quote": {
                    "symbol": "SYN",
                    "bid": "109",
                    "ask": "110",
                    "bid_size": 1,
                    "ask_size": 1,
                    "timestamp": at,
                    "available_at": at,
                },
            }
            partial = call(48, tick)["result"]
            assert len(partial["fills"]) == 1
            fill = partial["fills"][0]
            fills.append(fill)
            cmd(
                45,
                "ack",
                "execution-" + str(index),
                child_id=order["id"],
                fill={k: v for k, v in fill.items() if k != "order_id"},
            )
            assert Decimal(fill["price"]) == int(Decimal(fill["price"]))
            cmd(
                44,
                "fill",
                "oms-fill-" + str(index),
                order_id=order["id"],
                execution={
                    "execution_id": fill["id"],
                    "quantity_lots": fill["quantity"],
                    "price_ticks": int(Decimal(fill["price"])),
                },
            )
            normalized = {
                "execution_id": fill["id"],
                "symbol": "SYN",
                "currency": "USD",
                "side": "buy",
                "quantity": str(fill["quantity"]),
                "price": fill["price"],
                "fee": fill["fee"],
                "timestamp": fill["timestamp"],
            }
            cmd(51, "fill", "portfolio-" + str(index), fill=normalized)
            held = call(51, {"action": "snapshot"})["state"]
            assert held["cash"]["USD"] == partial["cash"]
            equity = Decimal(partial["cash"]) + Decimal(110) * (index + 1)
            call(
                59,
                {
                    "action": "settle",
                    "id": "settle-" + str(index),
                    "order_id": order["id"],
                    "remaining_quantity": str(1 - index),
                    "risk": {
                        "equity": str(equity),
                        "peak_equity": "1000",
                        "positions": [{"symbol": "SYN", "quantity": str(index + 1), "mark": "110"}],
                        "timestamp": now(),
                    },
                },
            )
        assert call(44, {"action": "snapshot"})["state"]["orders"][order["id"]]["state"] == "filled"
        held = call(48, {"action": "snapshot"})["state"]
        assert Decimal(held["cash"]) == Decimal("779.78") and held["positions"]["SYN"] == 2
        audited = fixture(37)
        audited.update(
            artifact=art,
            orders=[
                {
                    **order,
                    "decision_at": decision_at,
                    "submitted_at": held["orders"][order["id"]]["submitted_at"],
                    "position_before": 0,
                    "history": history,
                }
            ],
            fills=fills,
            final_cash=held["cash"],
            final_position=2,
        )
        verified = call(37, audited)
        assert verified["passed"]
        broken = {**audited, "final_cash": "1000"}
        assert not call(37, broken)["passed"]
        normalized = [
            {
                "execution_id": f["id"],
                "symbol": "SYN",
                "currency": "USD",
                "side": "buy",
                "quantity": str(f["quantity"]),
                "price": f["price"],
                "fee": f["fee"],
                "order_id": f["order_id"],
            }
            for f in fills
        ]
        assert call(50, {"internal": normalized, "external": normalized, "tolerance": "0"})[
            "reconciled"
        ]
        review_claim = call(
            40,
            {"action": "claim", "id": "claim-review", "plan_id": "desk", "task_id": "verify"},
            overrides={"DESK_PRINCIPAL": "reviewer"},
        )["result"]
        call(
            40,
            {
                "action": "complete",
                "id": "review-complete",
                "plan_id": "desk",
                "task_id": "verify",
                "fence": review_claim["fence"],
                "result": {
                    "status": "succeeded",
                    "cost": 2,
                    "artifact_sha256": sha,
                    "evidence_ids": [digest(verified), digest(validated)],
                },
            },
            overrides={"DESK_PRINCIPAL": "reviewer"},
        )
        assert call(40, {"action": "snapshot"})["state"]["plans"]["desk"]["spent"] == 5
        cmd(
            65,
            "register",
            "incubate",
            candidate_id="synthetic",
            artifact=art,
            max_paper_notional="1000",
        )
        for stage, registry_kind, incubator_kind, evidence_result in [
            ("verified", "verification", "verification", verified),
            ("validated", "validation", "validation", validated),
            ("paper", "paper", "risk", held),
        ]:
            ev = {
                "kind": registry_kind,
                "strategy_sha256": sha,
                "passed": True,
                "observed_at": now(),
                "reference": digest(evidence_result),
            }
            cmd(
                39,
                "evidence",
                "registry-evidence-" + stage,
                name="synthetic",
                version=1,
                evidence=ev,
            )
            cmd(
                39, "promote", "registry-promote-" + stage, name="synthetic", version=1, stage=stage
            )
            cmd(
                65,
                "evidence",
                "incubator-evidence-" + stage,
                candidate_id="synthetic",
                evidence={**ev, "kind": incubator_kind},
            )
            cmd(65, "promote", "incubator-promote-" + stage, candidate_id="synthetic", stage=stage)
        cmd(
            39,
            "activate",
            "activate",
            name="synthetic",
            version=1,
            reason="synthetic paper-only demonstration",
        )
        assert call(39, {"action": "snapshot"})["effective_active"] == "synthetic:1"
        call(
            65,
            {"action": "promote", "id": "no-live", "candidate_id": "synthetic", "stage": "live"},
            2,
        )
        # A second isolated paper account exercises actual 46 → 59 → 48 acknowledgements.
        algo_risk = {"ENFORCEMENT_ROOT": str(root / "algo-risk")}
        algo_paper = {"PAPER_ROOT": str(root / "algo-paper")}
        initialize_risk(algo_risk)
        cmd(
            46,
            "configure",
            "algo-config",
            artifact=art,
            validation={
                "strategy_sha256": sha,
                "passed": validated["passed"],
                "observed_at": now(),
                "reference": digest(validated),
            },
        )
        bar = "synthetic-bar"
        intent_id = digest({"strategy": sha, "bar": bar})
        risk = approve(intent_id, algo_risk)
        at = now()
        event = {
            "action": "event",
            "id": "algo-event",
            "bar_id": bar,
            "history": history,
            "decision_at": at,
            "quote": {"symbol": "SYN", "price": "120", "available_at": at},
            "risk": risk,
        }
        generated = call(46, event)["result"]["intent"]
        assert generated["id"] == intent_id and call(46, event)["duplicate"]
        call(48, fixture(48), overrides=algo_paper)
        call(
            48,
            {
                "action": "submit",
                "id": "algo-submit",
                "order": {
                    k: generated[k]
                    for k in ["id", "symbol", "side", "quantity", "limit_price", "route"]
                },
            },
            overrides=algo_paper,
        )
        time.sleep(0.12)
        at = now()
        filled = call(
            48,
            {
                "action": "tick",
                "id": "algo-tick",
                "quote": {
                    "symbol": "SYN",
                    "bid": "109",
                    "ask": "110",
                    "bid_size": 2,
                    "ask_size": 2,
                    "timestamp": at,
                    "available_at": at,
                },
            },
            overrides=algo_paper,
        )["result"]
        execution = filled["fills"][0]
        assert (
            cmd(
                46,
                "ack",
                "algo-ack",
                intent_id=intent_id,
                fill={k: execution[k] for k in ["id", "quantity", "timestamp"]},
            )["result"]["position"]
            == 2
        )
        call(
            59,
            {
                "action": "settle",
                "id": "algo-settle",
                "order_id": intent_id,
                "remaining_quantity": "0",
                "risk": {
                    "equity": "999.78",
                    "peak_equity": "1000",
                    "positions": [{"symbol": "SYN", "quantity": "2", "mark": "110"}],
                    "timestamp": now(),
                },
            },
            overrides=algo_risk,
        )
        cmd(46, "kill", "algo-kill", reason="end synthetic run")
        call(46, {**event, "id": "after-kill", "bar_id": "another", "decision_at": now()}, 2)
        call(48, {"action": "kill", "id": "paper-kill", "reason": "stop"}, overrides=algo_paper)
        call(
            48,
            {"action": "submit", "id": "after-kill", "order": {**order, "id": "new"}},
            2,
            algo_paper,
        )
        twin = call(60, fixture(60))
        assert (
            Decimal(twin["cash_residual"]) == 0
            and twin["inventory_residual"] == 0
            and twin == call(60, fixture(60))
        )
        verify_boundaries(call, fixture, root)
        cmd(
            39,
            "evidence",
            "new-failed-validation",
            name="synthetic",
            version=1,
            evidence={
                "kind": "validation",
                "strategy_sha256": sha,
                "passed": False,
                "observed_at": now(),
                "reference": "seeded new independent validation failure",
            },
        )
        selection = call(39, {"action": "snapshot"})
        assert selection["state"]["active"] is None and selection["effective_active"] is None
        call(
            39,
            {
                "action": "activate",
                "id": "blocked-reactivation",
                "name": "synthetic",
                "version": 1,
                "reason": "must honor the latest failed result",
            },
            2,
        )
        # Authenticate against real 75, authorize in 78, export read events to real 76.
        password = secrets.token_urlsafe(32)
        reader_password = secrets.token_urlsafe(32)
        iam = workspace / "security-and-access-management"
        iam_env = {
            **env,
            "IAM_DATABASE": str(root / "iam.db"),
            "IAM_KEY_FILE": str(root / "iam.key"),
            "SYNTHETIC_IAM_PASSWORD": password,
        }
        bootstrap = "import os;from platform_iam.cli import initialize;from platform_iam.config import Settings;initialize(Settings.from_env(),'admin',os.environ['SYNTHETIC_IAM_PASSWORD'])"
        subprocess.run(  # noqa: S603 — fixed trusted installed sibling command, no shell
            [str(iam / ".venv/bin/python"), "-c", bootstrap],
            env=iam_env,
            check=True,
            capture_output=True,
            timeout=15,
        )  # noqa: S603 — fixed trusted sibling bootstrap, no shell or credential argument
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]

        def iam_request(method, path, body=None, token=None):
            req = request.Request(
                f"http://127.0.0.1:{port}" + path,
                data=json.dumps(body).encode() if body is not None else None,
                method=method,
                headers={
                    "Content-Type": "application/json",
                    **({"Authorization": "Bearer " + token} if token else {}),
                },
            )
            with request.urlopen(req, timeout=3) as response:  # noqa: S310 — fixed loopback IAM
                raw = response.read()
                return json.loads(raw) if raw else None  # noqa: S310 — fixed ephemeral loopback IAM

        process = subprocess.Popen(  # noqa: S603 — fixed trusted loopback sibling server
            [str(iam / ".venv/bin/platform-iam"), "serve", "--port", str(port)],
            env=iam_env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )  # noqa: S603 — fixed installed sibling server on loopback
        server = None
        thread = None
        try:
            for _ in range(100):
                try:
                    if iam_request("GET", "/health")["status"] == "ok":
                        break
                except (error.URLError, TimeoutError):
                    time.sleep(0.05)
            else:
                raise AssertionError("IAM readiness failed")
            admin = iam_request(
                "POST", "/v1/sessions", {"username": "admin", "password": password}
            )["access_token"]
            iam_request(
                "POST",
                "/v1/users",
                {"username": "reader", "password": reader_password, "roles": []},
                admin,
            )
            reader = iam_request(
                "POST", "/v1/sessions", {"username": "reader", "password": reader_password}
            )["access_token"]
            cmd(
                78,
                "configure",
                "centre-config",
                policies=[
                    {"principal": "admin", "components": list(range(1, 79))},
                    {"principal": "reader", "components": [48]},
                ],
                max_age_seconds=300,
            )
            # Every original ID has a recorded actual workflow result; these are not live probes.
            for identity in range(1, 79):
                payload = {
                    "verification": "Passed actual synthetic workflow; not a live health probe",
                    "component_id": identity,
                }
                if identity == 48:
                    payload.update(cash=held["cash"], positions=held["positions"])
                if identity == 60:
                    payload.update(
                        cash_residual=twin["cash_residual"],
                        inventory_residual=twin["inventory_residual"],
                    )
                status = "unavailable" if identity == 55 else "healthy"
                observed = (
                    (datetime.now(UTC) - timedelta(hours=1)).isoformat()
                    if identity == 63
                    else now()
                )
                cmd(
                    78,
                    "ingest",
                    "snapshot-" + str(identity),
                    snapshot={
                        "component_id": identity,
                        "name": "Component " + str(identity),
                        "observed_at": observed,
                        "status": status,
                        "payload": payload,
                        "source_sha256": digest(payload),
                    },
                )
            server = make_server(
                root / "command",
                {"admin": "0" * 64, "reader": "0" * 64},
                iam_url=f"http://127.0.0.1:{port}",
            )
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()

            def web(principal, token, path="/api/view"):
                auth = base64.b64encode(f"{principal}:{token}".encode()).decode()
                req = request.Request(
                    f"http://127.0.0.1:{server.server_port}" + path,
                    headers={"Authorization": "Basic " + auth},
                )
                try:
                    with request.urlopen(req, timeout=4) as response:  # noqa: S310 — fixed loopback command centre
                        return response.status, response.read()  # noqa: S310 — explicit loopback command centre
                except error.HTTPError as exc:
                    return exc.code, exc.read()

            status, body = web("reader", reader)
            view = json.loads(body)
            assert (
                status == 200
                and len(view["components"]) == 1
                and view["components"][0]["component_id"] == 48
            )
            status, body = web("admin", admin)
            view = json.loads(body)
            assert (
                status == 200
                and len(view["components"]) == 78
                and view["counts"]["stale"] == 1
                and view["counts"]["unavailable"] == 1
            )
            assert web("admin", admin, "/")[0] == 200
            iam_request("DELETE", "/v1/sessions/current", token=reader)
            assert web("reader", reader)[0] == 401
            process.terminate()
            process.wait(timeout=5)
            assert web("admin", admin)[0] == 503
        finally:
            if server:
                server.shutdown()
                server.server_close()
            if thread:
                thread.join(timeout=2)
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)
        events = call(78, {"action": "snapshot"})["state"]["events"]
        assert (
            any(e["outcome"] == "allowed" for e in events)
            and any(e["outcome"] == "denied" for e in events)
            and any(e["outcome"] == "unavailable" for e in events)
        )
        audit = workspace / "audit-and-governance"
        audit_env = {
            **env,
            "AUDIT_DATABASE": str(root / "audit.db"),
            "AUDIT_KEY_FILE": str(root / "audit.key"),
        }

        def audit_call(args):
            out = subprocess.run(  # noqa: S603 — fixed trusted installed sibling command, no shell
                [str(audit / ".venv/bin/platform-audit"), *args],
                env=audit_env,
                capture_output=True,
                text=True,
                timeout=15,
            )  # noqa: S603 — actual fixed installed audit CLI
            assert out.returncode == 0, out.stderr
            return json.loads(out.stdout)

        audit_call(["init"])
        exported = [
            {
                "event_id": "centre-" + str(i),
                "component_id": 78,
                "kind": "audit",
                "actor": e["principal"],
                "action": "command-centre-read",
                "resource": "command-centre:"
                + (e["path"].strip("/").replace("/", ":") or "overview"),
                "source_digest": digest(e),
                "outcome": {"allowed": "success", "denied": "denied", "unavailable": "failure"}[
                    e["outcome"]
                ],
                "occurred_at": e["at"],
                "correlation_id": "platform-integration",
            }
            for i, e in enumerate(events)
        ]
        path = root / "audit-events.json"
        path.write_text(json.dumps(exported))
        audit_call(["append", "--file", str(path)])
        checkpoint = audit_call(["checkpoint"])
        checkpoint_path = root / "checkpoint.json"
        checkpoint_path.write_text(json.dumps(checkpoint))
        integrity = audit_call(["verify", "--checkpoint", str(checkpoint_path)])
        assert integrity["checkpoint_verified"] and integrity["count"] == len(exported)
        for n in range(1, 79):
            if n in slugs and n not in {59, 51, 50, 44}:
                call(n, {"private_secret": "must-not-leak"}, 2)
    print(
        "PASS: all seventy-eight actual component scopes; prior sixty-three workflow plus cited hypotheses → formal safe strategy → independent hygiene/build/experiment → preregistered IID holdout → risk-reserved scheduled paper execution → partial broker/OMS/portfolio/risk settlement → independent trace/reconciliation → evidence-gated registry/incubation → safe algo paper outbox/kill. Maximum-ID handoffs and failed-evidence reactivation denial, fenced desk handoffs, conserved seeded twin, real IAM-authenticated 78-snapshot command centre, permission isolation, revoked-token denial, IAM-outage fail-closed and real signed audit integrity passed. Synthetic scoped local releases only; no arbitrary strategy code, empirical profitability, calibrated market realism, remote production deployment or live trading."
    )


if __name__ == "__main__":
    main()
