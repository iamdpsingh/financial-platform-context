"""Real installed CLIs: ten research components plus the existing ten foundations."""

import argparse
import array
import json
import os
import subprocess
import tempfile
import wave
from decimal import Decimal
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[2])
    workspace = parser.parse_args().workspace.resolve()
    own = Path(__file__).resolve().parents[1]
    slugs = [
        "financial-filing-intelligence",
        "corporate-fundamental-analysis",
        "insider-cluster-buy-radar",
        "institutional-holding-intelligence",
        "earnings-call-intelligence",
        "earnings-call-stress-detector",
        "financial-valuation-engine",
        "equity-market-intelligence",
        "commodity-intelligence",
        "fixed-income-intelligence",
    ]
    projects = {
        slug: own if slug == "fixed-income-intelligence" else workspace / slug for slug in slugs
    }
    prior = workspace / "multi-agent-orchestration"
    previous = subprocess.run(  # noqa: S603 — fixed trusted sibling script, no shell
        [
            str(prior / ".venv/bin/python"),
            str(prior / "scripts/integration_foundation.py"),
            "--workspace",
            str(workspace),
        ],
        capture_output=True,
        text=True,
        timeout=150,
    )  # noqa: S603 — fixed trusted sibling verification script
    assert previous.returncode == 0 and "PASS:" in previous.stdout, previous.stderr
    with tempfile.TemporaryDirectory(prefix="twenty-component-research-") as directory:
        root = Path(directory)
        env = {
            **os.environ,
            **{name: str(root / name) for name in ["FILING_ROOT", "INSIDER_ROOT", "HOLDING_ROOT"]},
        }

        def fixture(slug):
            return json.loads((projects[slug] / "examples/request.json").read_text())

        def call(slug, request):
            path = root / "request.json"
            path.write_text(json.dumps(request))
            result = subprocess.run(  # noqa: S603 — fixed installed sibling CLI, no shell
                [str(projects[slug] / ".venv/bin" / slug), "run", "--file", str(path)],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )  # noqa: S603 — installed sibling CLI, no shell
            assert result.returncode == 0, f"{slug}: {result.stderr}"
            response = json.loads(result.stdout)
            assert (
                response["contract"] == "local-analysis-v1" and len(response["input_sha256"]) == 64
            )
            return response["result"]

        filing = "financial-filing-intelligence"
        fund = "corporate-fundamental-analysis"
        valuation = "financial-valuation-engine"
        original = fixture(filing)
        captured = call(filing, original)
        facts = call(filing, {"action": "as-of", "known_at": captured["captured_at"]})["facts"]
        assert len(facts) == 13
        mapping = {
            "Revenue": "revenue",
            "CostOfRevenue": "cost_of_revenue",
            "OperatingIncome": "operating_income",
            "NetIncome": "net_income",
            "Assets": "assets",
            "Liabilities": "liabilities",
            "Equity": "equity",
            "Cash": "cash",
            "Debt": "debt",
            "CurrentAssets": "current_assets",
            "CurrentLiabilities": "current_liabilities",
            "OperatingCashFlow": "operating_cash_flow",
            "Capex": "capex",
        }
        statement = fixture(fund)["statements"][0]
        statement["values"] = {"shares": "100"}
        statement["citations"] = {"shares": "explicit synthetic weighted-average share assumption"}
        for fact in facts:
            name = mapping[fact["concept"].split("}")[-1]]
            statement["values"][name] = fact["value"]
            statement["citations"][name] = json.dumps(fact["citation"], sort_keys=True)
        statement["captured_at"] = captured["captured_at"]
        metrics = call(fund, {"statements": [statement], "known_at": captured["captured_at"]})[
            "statements"
        ][0]
        assert (
            metrics["metrics"]["free_cash_flow"] == "130"
            and metrics["metrics"]["eps"] == "1"
            and metrics["balance_residual"] == "0"
        )
        assumptions = fixture(valuation)["assumptions"]
        assumptions.update(
            cash_flows=[metrics["metrics"]["free_cash_flow"]] * 2,
            cash=statement["values"]["cash"],
            debt=statement["values"]["debt"],
            shares=statement["values"]["shares"],
        )
        value = call(valuation, {"action": "dcf", "assumptions": assumptions})
        assert abs(Decimal(value["per_share"]) - 11) < Decimal("1e-40")
        amendment = json.loads(json.dumps(original))
        amendment["meta"].update(
            accession="amended",
            amends=original["meta"]["accession"],
            mode="replace",
            available_at="2026-02-01T00:00:00Z",
        )
        amendment["xml"] = amendment["xml"].replace(">1000<", ">1200<")
        call(filing, amendment)
        assert (
            call(filing, {"action": "as-of", "known_at": captured["captured_at"]})["facts"][0][
                "value"
            ]
            == "1000"
        )
        assert (
            call(filing, {"action": "as-of", "known_at": "2099-01-01T00:00:00Z"})["facts"][0][
                "value"
            ]
            == "1200"
        )
        insider = "insider-cluster-buy-radar"
        first = fixture(insider)
        call(insider, first)
        second = json.loads(json.dumps(first))
        second["meta"]["accession"] = "second"
        second["xml"] = second["xml"].replace(">11<", ">12<")
        call(insider, second)
        cluster = call(insider, {"action": "analyze", "known_at": "2099-01-01T00:00:00Z"})[
            "clusters"
        ][0]
        assert cluster["purchase_value"] == "400" and len(cluster["insiders"]) == 2
        holdings = "institutional-holding-intelligence"
        first = fixture(holdings)
        call(holdings, first)
        second = json.loads(json.dumps(first))
        second["meta"].update(
            accession="next", period="2026-03-31", available_at="2026-04-15T00:00:00Z"
        )
        second["xml"] = second["xml"].replace(">10<", ">20<")
        call(holdings, second)
        change = call(
            holdings,
            {
                "action": "analyze",
                "known_at": "2099-01-01T00:00:00Z",
                "from_period": "2025-12-31",
                "to_period": "2026-03-31",
                "issuer_map": {"123456789": "SYN"},
                "split_factors": {"SYN": "2"},
            },
        )["changes"][0]
        assert change["change"] == "0"
        transcripts = "earnings-call-intelligence"
        turns = call(transcripts, fixture(transcripts))["turns"]
        assert turns[-1]["signals"][0]["negated"]
        wav = root / "audio.wav"
        with wave.open(str(wav), "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(8000)
            audio.writeframes(
                array.array(
                    "h", [8192 if (i // 10) % 2 == 0 else -8192 for i in range(8000)]
                ).tobytes()
            )
        acoustics = "earnings-call-stress-detector"
        request = fixture(acoustics)
        request["wav_path"] = str(wav)
        request["segments"] = [
            {
                "speaker": t["speaker"],
                "text": t["text"],
                "start_ms": i * 333,
                "end_ms": 1000 if i == 2 else (i + 1) * 333,
            }
            for i, t in enumerate(turns)
        ]
        measured = call(acoustics, request)
        assert measured["measurement_only"] and all(
            t["features"]["rms"] == 0.25 for t in measured["segments"]
        )
        equities = "equity-market-intelligence"
        equity = call(equities, fixture(equities))
        assert Decimal(equity["bars"][-1]["gross_total_return"]) == Decimal(".02")
        commodities = "commodity-intelligence"
        commodity = call(commodities, fixture(commodities))
        assert commodity["series"][0]["back_adjusted_price"] == "4"
        bonds = "fixed-income-intelligence"
        bond = call(bonds, fixture(bonds))
        assert abs(bond["clean_price"] - 100) < 1e-10
        yield_request = fixture(bonds)
        yield_request.pop("yield")
        yield_request["clean_price"] = str(bond["clean_price"])
        assert abs(call(bonds, yield_request)["yield"] - 0.05) < 1e-12
    print(
        "PASS: twenty real components verified; cited filing → as-of statement → exact FCFF → hand-checked DCF, amendment isolation, insider cluster, split-adjusted holdings, cited transcript → explicitly aligned PCM measurements, split/dividend equity return, negative-price commodity roll, bond price/yield roundtrip; prior ten-component event/model/agent/IAM/audit workflow passed. Synthetic fixtures; no market/stress model validity claimed."
    )


if __name__ == "__main__":
    main()
