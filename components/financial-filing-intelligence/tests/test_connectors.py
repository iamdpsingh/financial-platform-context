"""Tests for SEC EDGAR companyfacts JSON and NSE/BSE disclosure connectors."""

import json
import subprocess
import sys

import httpx
import pytest

from platform_filings.connectors import (
    extract_exchange_disclosure,
    extract_sec_companyfacts,
    fetch_and_parse_json,
    fetch_filing_bytes,
)
from platform_filings.engine import analyze


def test_sec_companyfacts_extraction_and_as_of_query(tmp_path, monkeypatch):
    monkeypatch.setenv("FILING_ROOT", str(tmp_path / "filings"))
    payload = {
        "cik": "0000320193",
        "facts": {
            "us-gaap": {
                "Revenues": {
                    "units": {
                        "USD": [
                            {
                                "val": 391035000000,
                                "start": "2025-09-28",
                                "end": "2026-09-26",
                                "filed": "2026-11-01",
                                "accn": "0000320193-26-000123",
                            }
                        ]
                    }
                },
                "Assets": {
                    "units": {
                        "USD": [{"val": 365000000000, "end": "2026-09-26", "filed": "2026-11-01"}]
                    }
                },
            }
        },
    }
    replay_file = tmp_path / "companyfacts.json"
    replay_file.write_text(json.dumps(payload))

    res = analyze(
        {
            "action": "ingest-sec-facts",
            "url": "https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json",
            "replay_path": str(replay_file),
            "concepts": ["Revenues"],
        }
    )
    assert res["facts"] == 1

    # Before filing availability -> 0 disclosures; after capture -> 1 cited fact
    before = analyze({"action": "as-of", "known_at": "2026-11-01T20:00:00Z"})
    assert before["disclosures"] == 0
    after = analyze({"action": "as-of", "known_at": res["captured_at"]})
    assert after["disclosures"] == 1
    assert after["facts"][0]["concept"] == "us-gaap:Revenues"
    assert after["facts"][0]["value"] == "391035000000"


def test_nse_bse_disclosure_and_httpx_transport(tmp_path, monkeypatch):
    monkeypatch.setenv("FILING_ROOT", str(tmp_path / "ex_filings"))
    nse_payload = {
        "accession": "NSE-RELIANCE-2026Q2",
        "period_start": "2026-07-01",
        "period_end": "2026-09-30",
        "disclosed_at": "2026-10-20T14:00:00Z",
        "currency": "INR",
        "items": [
            {"concept": "TotalRevenue", "value": "2400000000000"},
            {"concept": "NetProfit", "value": "195000000000"},
        ],
    }

    def nse_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "www.nseindia.com"
        return httpx.Response(200, json=nse_payload)

    parsed = fetch_and_parse_json(
        "https://www.nseindia.com/api/financial-results?symbol=RELIANCE",
        exchange="nse",
        user_agent="platform-filings/0.2",
        transport=httpx.MockTransport(nse_handler),
    )
    meta, facts = extract_exchange_disclosure(
        parsed,
        exchange="NSE",
        symbol="RELIANCE",
        source_url="https://www.nseindia.com/api/financial-results?symbol=RELIANCE",
    )
    assert meta["accession"] == "NSE-RELIANCE-2026Q2"
    assert len(facts) == 2

    res = analyze(
        {
            "action": "ingest-exchange",
            "exchange": "BSE",
            "symbol": "TCS",
            "url": "https://api.bseindia.com/BseIndiaAPI/api/CorpResults",
            "payload": {
                "period_end": "2026-09-30",
                "disclosed_at": "2026-10-15T12:00:00Z",
                "items": [{"concept": "OperatingMargin", "value": "24.5", "unit": "PCT"}],
            },
        }
    )
    assert res["facts"] == 1


def test_connector_allowlists_and_cli(tmp_path):
    with pytest.raises(ValueError):
        fetch_filing_bytes("https://evil.example/sec.json", exchange="sec")
    with pytest.raises(ValueError):
        fetch_filing_bytes("https://data.sec.gov/test.json", exchange="sec", user_agent="no-email")
    with pytest.raises(ValueError):
        fetch_filing_bytes("https://www.sec.gov/test.json", exchange="unknown")
    with pytest.raises(ValueError):
        extract_sec_companyfacts({}, source_url="https://data.sec.gov/x")
    with pytest.raises(ValueError):
        extract_exchange_disclosure({}, exchange="NYSE", symbol="IBM", source_url="https://x")
    with pytest.raises(ValueError):
        extract_exchange_disclosure(
            {"items": []}, exchange="NSE", symbol="INFY", source_url="https://www.nseindia.com/x"
        )

    def err_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403)

    with pytest.raises(ValueError):
        fetch_filing_bytes(
            "https://www.nseindia.com/api/test",
            exchange="nse",
            transport=httpx.MockTransport(err_handler),
        )

    req_file = tmp_path / "req.json"
    req_file.write_text(
        json.dumps(
            {
                "action": "ingest-exchange",
                "exchange": "NSE",
                "symbol": "INFY",
                "url": "https://www.nseindia.com/api/results",
                "payload": {
                    "period_end": "2026-09-30",
                    "disclosed_at": "2026-10-12T10:00:00Z",
                    "items": [{"concept": "Revenue", "value": "400000000000"}],
                },
            }
        )
    )
    proc = subprocess.run(  # noqa: S603 — fixed Python module CLI test
        [sys.executable, "-m", "platform_filings.cli", "run", "--file", str(req_file)],
        env={"FILING_ROOT": str(tmp_path / "cli_filings")},
        check=True,
        capture_output=True,
        text=True,
    )
    out = json.loads(proc.stdout)
    assert out["component_id"] == 17
    assert out["result"]["facts"] == 1
