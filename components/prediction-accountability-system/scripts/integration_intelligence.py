"""Actual installed CLIs: twenty new intelligence components plus prior twenty."""

import argparse
import json
import os
import subprocess
import tempfile
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[2])
    workspace = parser.parse_args().workspace.resolve()
    own = Path(__file__).resolve().parents[1]
    new = [
        "derivatives-analytics",
        "currency-intelligence",
        "macroeconomic-intelligence",
        "monetary-policy-intelligence",
        "personal-inflation-tracker",
        "global-economic-observatory",
        "global-news-intelligence",
        "geopolitical-intelligence",
        "regulatory-intelligence",
        "alternative-data-intelligence",
        "financial-news-verification",
        "financial-knowledge-graph",
        "supply-chain-intelligence",
        "global-event-impact-engine",
        "global-economic-contagion-engine",
        "economic-forecasting",
        "cross-asset-intelligence",
        "market-regime-detection",
        "market-sentiment-intelligence",
        "prediction-accountability-system",
    ]
    projects = {
        slug: own if slug == "prediction-accountability-system" else workspace / slug
        for slug in new
    }
    prior = workspace / "fixed-income-intelligence"
    previous = subprocess.run(  # noqa: S603 — trusted pinned sibling script, no shell
        [
            str(prior / ".venv/bin/python"),
            str(prior / "scripts/integration_research.py"),
            "--workspace",
            str(workspace),
        ],
        capture_output=True,
        text=True,
        timeout=180,
    )  # noqa: S603 — trusted pinned sibling integration, no shell
    assert previous.returncode == 0 and "PASS:" in previous.stdout, previous.stderr
    with tempfile.TemporaryDirectory(prefix="forty-component-intelligence-") as directory:
        root = Path(directory)
        env = {
            **os.environ,
            **{
                name: str(root / name)
                for name in [
                    "MACRO_ROOT",
                    "POLICY_ROOT",
                    "NEWS_ROOT",
                    "GEOPOLITICAL_ROOT",
                    "REGULATORY_ROOT",
                    "GRAPH_ROOT",
                    "ACCOUNTABILITY_ROOT",
                ]
            },
        }

        def fixture(slug):
            return json.loads((projects[slug] / "examples/request.json").read_text())

        def call(slug, value, expected=0):
            project = projects.get(slug, workspace / slug)
            path = root / "request.json"
            path.write_text(json.dumps(value))
            result = subprocess.run(  # noqa: S603 — trusted installed sibling CLI, no shell
                [str(project / ".venv/bin" / slug), "run", "--file", str(path)],
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )  # noqa: S603 — installed trusted sibling CLI and synthetic request file
            assert result.returncode == expected, f"{slug}: {result.stderr}"
            if expected:
                return None
            body = json.loads(result.stdout)
            assert body["contract"] == "local-analysis-v1" and len(body["input_sha256"]) == 64
            return body["result"]

        macro = "macroeconomic-intelligence"
        m = fixture(macro)
        receipt = call(macro, m)["receipts"][0]
        vintage = call(
            macro, {"action": "as-of", "known_at": receipt["captured_at"], "series": "SYN"}
        )
        assert len(vintage["observations"]) == 6
        revised = json.loads(json.dumps(m["records"][0]))
        revised.update(id="late-revision", available_at="2026-03-01T00:00:00Z")
        revised["payload"]["value"] = "999"
        call(macro, {"action": "ingest", "records": [revised]})
        assert (
            call(macro, {"action": "as-of", "known_at": receipt["captured_at"], "series": "SYN"})[
                "observations"
            ][0]["payload"]["value"]
            == "10"
        )
        # Use actual captured vintages at a current origin; target is not yet observed.
        forecasting = "economic-forecasting"
        origin = datetime.now(UTC).isoformat()
        periods = [f"2025-{i:02d}-01" for i in range(1, 9)]
        observations = [
            {
                "period": r["payload"]["period"],
                "value": r["payload"]["value"],
                "available_at": r["available_at"],
                "captured_at": r["captured_at"],
                "revision": r["id"],
                "citation": r["payload"]["citation"],
            }
            for r in vintage["observations"]
        ]
        forecast = call(
            forecasting,
            {
                "observations": observations,
                "periods": periods,
                "origins": [origin],
                "horizon": 2,
                "model": "drift",
                "season_length": 2,
                "known_at": origin,
            },
        )
        assert [f["forecast"] for f in forecast["forecasts"]] == [70, 80] and forecast[
            "evaluated_count"
        ] == 0
        account = "prediction-accountability-system"
        f = fixture(account)["forecast"]
        f.update(
            id="live-origin",
            target_at=(datetime.now(UTC) + timedelta(seconds=2)).isoformat(),
            value=str(int(forecast["forecasts"][0]["forecast"])),
            lower="60",
            upper="80",
            citation="actual macro vintage adapter; synthetic scheduled outcome",
        )
        registered = call(account, {"action": "register", "forecast": f})
        assert datetime.fromisoformat(
            registered["registered_at"].replace("Z", "+00:00")
        ) < datetime.fromisoformat(f["target_at"])
        assert call(account, {"action": "register", "forecast": f})["duplicate"]
        outcome = {
            "id": "target-first",
            "forecast_id": f["id"],
            "observed_at": f["target_at"],
            "available_at": f["target_at"],
            "value": "72",
            "citation": "synthetic matured target for workflow testing",
        }
        call(account, {"action": "outcome", "outcome": outcome}, 2)
        policy = "monetary-policy-intelligence"
        call(policy, fixture(policy))
        rate = call(
            policy,
            {
                "action": "as-of",
                "bank": "SYNBANK",
                "known_at": "2099-01-01T00:00:00Z",
                "effective_at": "2026-02-01T00:00:00Z",
            },
        )["rate"]
        derivative = "derivatives-analytics"
        option = fixture(derivative)
        option["option"]["rate"] = rate
        price = call(derivative, option)["price"]
        iv = call(
            derivative, {**option, "action": "implied-volatility", "market_price": str(price)}
        )["implied_volatility"]
        assert abs(iv - 0.2) < 1e-10
        fx = "currency-intelligence"
        assert call(fx, fixture(fx))["rounded_total"] == "22.00"
        inflation = "personal-inflation-tracker"
        assert Decimal(call(inflation, fixture(inflation))["fixed_basket_index"]) == 120
        observatory = "global-economic-observatory"
        assert call(observatory, fixture(observatory))["missing_countries"] == ["CC"]
        news = "global-news-intelligence"
        base = fixture(news)["records"][0]
        stories = []
        for i in (1, 2):
            story = json.loads(json.dumps(base))
            story["id"] = "number" + str(i)
            story["payload"].update(
                story_id="number" + str(i),
                origin="agency" + str(i),
                body="Synthetic revenue was 10 USD.",
                url="https://example.invalid/" + str(i),
            )
            stories.append(story)
        call(news, {"action": "ingest", "records": stories})
        reported = call(news, {"action": "as-of", "known_at": "2099-01-01T00:00:00Z"})["stories"]
        sources = []
        evidence = []
        for group in reported:
            r = group["representative"]
            p = r["payload"]
            source = {
                "id": r["id"],
                "origin": p["origin"],
                "url": p["url"],
                "body": p["body"],
                "available_at": r["available_at"],
            }
            sources.append(source)
            evidence.append(
                {
                    "claim_id": "c1",
                    "source_id": source["id"],
                    "start": 0,
                    "end": len(source["body"]),
                    "quote": source["body"],
                    "value": "10",
                }
            )
        verification = "financial-news-verification"
        request = fixture(verification)
        request.update(sources=sources, evidence=evidence)
        assert call(verification, request)["claims"][0]["status"] == "corroborated_reports"
        geo = "geopolitical-intelligence"
        call(geo, fixture(geo))
        assert (
            call(geo, {"action": "as-of", "known_at": "2099-01-01T00:00:00Z"})["events"][0][
                "status"
            ]
            == "reported"
        )
        regulatory = "regulatory-intelligence"
        call(regulatory, fixture(regulatory))
        assert call(
            regulatory,
            {
                "action": "as-of",
                "known_at": "2099-01-01T00:00:00Z",
                "effective_at": "2026-04-01T00:00:00Z",
                "jurisdiction": "AA",
            },
        )["rules"][0]["effective_under_supplied_status"]
        alternative = "alternative-data-intelligence"
        assert call(alternative, fixture(alternative))["observations"][0]["coverage"] == "0.5"
        graph = "financial-knowledge-graph"
        g = fixture(graph)
        call(graph, g)
        queried = call(
            graph,
            {
                "action": "query",
                "known_at": "2099-01-01T00:00:00Z",
                "effective_at": "2026-06-01T00:00:00Z",
                "start": "A",
                "target": "C",
                "alias": "Shared",
            },
        )
        assert queried["resolution"] == "ambiguous"
        supply = "supply-chain-intelligence"
        s = fixture(supply)
        s["links"] = [
            {
                "id": e["id"],
                "supplier": e["source"],
                "customer": e["target"],
                "input_share": ".5" if e["id"] == "ab" else ".4",
                "valid_from": e["valid_from"],
                "valid_to": e["valid_to"],
                "available_at": e["available_at"],
                "citation": e["citation"],
            }
            for e in queried["edges"]
            if e["relation"] == "supplies" and e["stance"] == "asserted"
        ]
        paths = call(supply, s)["paths"]
        assert Decimal(paths[1]["path_exposure"]) == Decimal(".2")
        impact = "global-event-impact-engine"
        hypothesis = fixture(impact)
        hypothesis["channels"][0]["coefficient"] = "-" + paths[1]["path_exposure"]
        hypothesis["channels"][0]["supporting_evidence"][0]["citation"] = paths[1]["citations"][0]
        assert Decimal(
            call(impact, hypothesis)["scenarios"][0]["hypothetical_response"]
        ) == Decimal("-.02")
        contagion = "global-economic-contagion-engine"
        assert Decimal(call(contagion, fixture(contagion))["conservation_residual"]) == 0
        cross = "cross-asset-intelligence"
        returns = call(cross, fixture(cross))
        assert abs(returns["pairs"][0]["beta_right_on_left"] - 2) < 1e-12
        regime = "market-regime-detection"
        r = fixture(regime)
        r["observations"] = [
            {
                "date": date,
                "return": str(value),
                "available_at": date + "T23:00:00Z",
                "citation": "cross-asset normalized synthetic return",
            }
            for date, value in returns["base_returns"]["A"].items()
        ]
        r["confirmation"] = 1
        assert call(regime, r)["history"][-1]["state"] == "bullish"
        transcript_request = json.loads(
            (workspace / "earnings-call-intelligence/examples/request.json").read_text()
        )
        turn = call("earnings-call-intelligence", transcript_request)["turns"][0]
        sentiment = "market-sentiment-intelligence"
        sent = fixture(sentiment)
        sent["items"] = sent["items"][:1]
        sent["items"][0].update(
            score=str(turn["net_signal"]),
            quote=turn["text"],
            citation=json.dumps(turn["citation"], sort_keys=True),
        )
        assert call(sentiment, sent)["score"] > 0
        target = datetime.fromisoformat(f["target_at"])
        remaining = (target - datetime.now(UTC)).total_seconds()
        time.sleep(max(0, remaining) + 0.05)
        call(account, {"action": "outcome", "outcome": outcome})
        scores = call(
            account,
            {
                "action": "score",
                "known_at": datetime.now(UTC).isoformat(),
                "outcome_revision_policy": "first",
            },
        )["forecasts"]
        assert scores[0]["absolute_error"] == "2"
        edited = {**f, "value": "71"}
        call(account, {"action": "register", "forecast": edited}, 2)
    print(
        "PASS: forty real components; actual macro vintages → baseline forecast → actual-time preregistration/matured scoring, policy rate → option price/IV, cited news → corroboration, graph → supply → explicit impact hypothesis, contagion conservation, normalized cross-asset returns → causal regime, cited transcript → sentiment; FX/inflation/country/alternative/regulatory/geopolitical checks and prior twenty-component workflow passed. Synthetic scenarios/annotations; no calibrated truth, causality, forecasting or trading validity claimed."
    )


if __name__ == "__main__":
    main()
