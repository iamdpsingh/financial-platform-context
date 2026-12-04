"""Tests for connector-source-v2 live-ready adapters, rate limits, secrets, and replay."""

import json
import subprocess
import sys

import httpx
import pytest

from platform_ingestion.common import ComponentError
from platform_ingestion.connectors import TokenBucket, resolve_secret, run_connector
from platform_ingestion.ingest import Ingestor


def _clock_and_sleep():
    t = [0.0]
    sleeps = []

    def clock():
        return t[0]

    def sleep(dt):
        sleeps.append(dt)
        t[0] += dt

    return clock, sleep, sleeps


def test_sec_edgar_companyfacts_and_submissions_connectors(tmp_path):
    store = Ingestor(tmp_path / "ing", clock=lambda: "2026-12-04T12:00:00Z")
    facts_payload = {
        "cik": "0000320193",
        "facts": {
            "us-gaap": {
                "Revenues": {
                    "units": {
                        "USD": [
                            {
                                "val": 100.5,
                                "end": "2026-09-30",
                                "filed": "2026-11-01",
                                "accn": "0001-26-0001",
                                "form": "10-K",
                            },
                            {"end": "2026-06-30"},
                        ]
                    }
                }
            }
        },
    }
    sub_payload = {
        "cik": "0000320193",
        "filings": {
            "recent": {
                "accessionNumber": ["0001-26-0002"],
                "filingDate": ["2026-11-15"],
                "form": ["8-K"],
                "primaryDocument": ["d8k.htm"],
            }
        },
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if "companyfacts" in str(request.url):
            assert request.headers["User-Agent"] == "QuantResearch contact@example.org"
            return httpx.Response(200, json=facts_payload, headers={"ETag": '"v1"'})
        return httpx.Response(200, json=sub_payload)

    transport = httpx.MockTransport(handler)
    res1 = run_connector(
        store,
        {
            "connector_id": "sec_facts",
            "provider": "sec_edgar",
            "endpoint": "https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json",
            "allowed_hosts": ["data.sec.gov"],
            "user_agent": "QuantResearch contact@example.org",
            "rights_declaration": "SEC EDGAR public filings",
        },
        transport=transport,
    )
    assert res1["inserted"] == 1
    assert res1["provider_skipped"] == 1

    res2 = run_connector(
        store,
        {
            "connector_id": "sec_subs",
            "provider": "sec_edgar",
            "endpoint": "https://data.sec.gov/submissions/CIK0000320193.json",
            "user_agent": "QuantResearch contact@example.org",
            "rights_declaration": "SEC EDGAR public filings",
        },
        transport=transport,
    )
    assert res2["inserted"] == 1
    recs = store.records()
    assert any(r["payload"].get("value") == "100.5" for r in recs)
    assert any(r["payload"].get("form") == "8-K" for r in recs)


def test_fred_query_secret_retry_and_304_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("INGESTION_SECRET_FRED_KEY", "secret-token-xyz")
    store = Ingestor(tmp_path / "ing", clock=lambda: "2026-12-04T12:00:00Z")
    clock, sleep, sleeps = _clock_and_sleep()
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((str(request.url), dict(request.headers)))
        assert "api_key=secret-token-xyz" in str(request.url)
        if len(calls) == 1:
            return httpx.Response(429, headers={"Retry-After": "1"})
        if len(calls) == 2:
            return httpx.Response(
                200,
                json={
                    "observations": [
                        {"date": "2026-10-01", "value": "314.2"},
                        {"date": "2026-11-01", "value": "."},
                    ]
                },
                headers={"ETag": '"fred-1"', "Last-Modified": "Wed, 02 Dec 2026 00:00:00 GMT"},
            )
        assert request.headers.get("if-none-match") == '"fred-1"'
        return httpx.Response(304)

    cfg = {
        "connector_id": "fred_cpi",
        "provider": "fred",
        "endpoint": "https://api.stlouisfed.org/fred/series/observations",
        "params": {"series_id": "CPIAUCSL", "file_type": "json"},
        "auth_secret_alias": "fred_key",
        "auth_query_param": "api_key",
        "rights_declaration": "FRED public series",
    }
    first = run_connector(
        store, cfg, transport=httpx.MockTransport(handler), clock=clock, sleep=sleep
    )
    assert first["inserted"] == 1
    assert first["provider_skipped"] == 1
    assert first["not_modified"] is False
    assert 1 in sleeps

    second = run_connector(
        store, cfg, transport=httpx.MockTransport(handler), clock=clock, sleep=sleep
    )
    assert second["not_modified"] is True
    assert second["inserted"] == 0


def test_yahoo_alpha_vantage_rss_and_atom_replay(tmp_path):
    store = Ingestor(tmp_path / "ing", clock=lambda: "2026-12-04T12:00:00Z")

    yahoo_file = tmp_path / "yahoo.json"
    yahoo_file.write_text(
        json.dumps(
            {
                "chart": {
                    "result": [
                        {
                            "meta": {"symbol": "AAPL"},
                            "timestamp": [1733011200, 1733097600],
                            "indicators": {
                                "quote": [
                                    {
                                        "open": [230.0, None],
                                        "high": [232.5, None],
                                        "low": [229.0, None],
                                        "close": [231.25, None],
                                        "volume": [1000, None],
                                    }
                                ]
                            },
                        }
                    ]
                }
            }
        )
    )
    y_res = run_connector(
        store,
        {
            "connector_id": "yahoo_aapl",
            "provider": "yahoo_finance",
            "endpoint": "https://query1.finance.yahoo.com/v8/finance/chart/AAPL",
            "replay_fixture_path": str(yahoo_file),
            "rights_declaration": "Recorded fixture for local testing",
        },
    )
    assert y_res["inserted"] == 1
    assert y_res["provider_skipped"] == 1

    av_file = tmp_path / "av.json"
    av_file.write_text(
        json.dumps(
            {
                "Meta Data": {"2. Symbol": "MSFT"},
                "Time Series (Daily)": {
                    "2026-12-01": {
                        "1. open": "420.10",
                        "2. high": "425.00",
                        "3. low": "419.50",
                        "4. close": "424.25",
                        "5. volume": "5000",
                    }
                },
            }
        )
    )
    av_res = run_connector(
        store,
        {
            "connector_id": "av_msft",
            "provider": "alpha_vantage",
            "endpoint": "https://www.alphavantage.co/query",
            "replay_fixture_path": str(av_file),
            "rights_declaration": "Recorded fixture",
        },
    )
    assert av_res["inserted"] == 1

    rss_file = tmp_path / "rss.xml"
    rss_file.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
  <item>
    <title>Central Bank Holds Rates</title>
    <link>https://news.example/1</link>
    <guid>news-1</guid>
    <pubDate>Thu, 03 Dec 2026 10:00:00 GMT</pubDate>
    <description>Policy unchanged.</description>
  </item>
  <item><title></title></item>
</channel></rss>"""
    )
    rss_res = run_connector(
        store,
        {
            "connector_id": "macro_rss",
            "provider": "rss_news",
            "endpoint": "https://news.example/rss",
            "replay_fixture_path": str(rss_file),
            "rights_declaration": "Syndicated public feed",
        },
    )
    assert rss_res["inserted"] == 1
    assert rss_res["provider_skipped"] == 1

    atom_file = tmp_path / "atom.xml"
    atom_file.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>atom-1</id>
    <title>GDP Revised Higher</title>
    <updated>2026-12-03T12:00:00Z</updated>
  </entry>
</feed>"""
    )
    atom_res = run_connector(
        store,
        {
            "connector_id": "macro_atom",
            "provider": "rss_news",
            "endpoint": "https://news.example/atom",
            "replay_fixture_path": str(atom_file),
            "rights_declaration": "Syndicated public feed",
        },
    )
    assert atom_res["inserted"] == 1


def test_connector_security_rate_limit_and_cli(tmp_path):
    store = Ingestor(tmp_path / "ing", clock=lambda: "2026-12-04T12:00:00Z")
    with pytest.raises(ValueError):
        run_connector(
            store,
            {
                "connector_id": "bad_host",
                "provider": "generic_json",
                "endpoint": "http://example.com/data",
                "rights_declaration": "test",
            },
        )
    with pytest.raises(ValueError):
        run_connector(
            store,
            {
                "connector_id": "bad_allow",
                "provider": "generic_json",
                "endpoint": "https://evil.example/data",
                "allowed_hosts": ["api.trusted.example"],
                "rights_declaration": "test",
            },
        )
    with pytest.raises(ValueError):
        run_connector(
            store,
            {
                "connector_id": "bad_auth",
                "provider": "generic_json",
                "endpoint": "https://user:pass@api.trusted.example/data",
                "rights_declaration": "test",
            },
        )
    with pytest.raises(ValueError):
        run_connector(
            store,
            {
                "connector_id": "missing_auth_target",
                "provider": "generic_json",
                "endpoint": "https://api.trusted.example/data",
                "auth_secret_alias": "some_secret",
                "rights_declaration": "test",
            },
        )
    with pytest.raises(ComponentError):
        resolve_secret("nonexistent_alias")

    clock, sleep, sleeps = _clock_and_sleep()
    bucket = TokenBucket(2.0, clock=clock, sleep=sleep)
    bucket.acquire()
    bucket.acquire()
    assert sleeps == [0.5]

    generic_file = tmp_path / "generic.json"
    generic_file.write_text(
        json.dumps(
            {
                "records": [
                    {
                        "id": "g1",
                        "event_time": "2026-12-01T00:00:00Z",
                        "available_at": "2026-12-01T01:00:00Z",
                        "metric": "42",
                    }
                ]
            }
        )
    )
    cfg_file = tmp_path / "cfg.json"
    cfg_file.write_text(
        json.dumps(
            {
                "connector_id": "generic_cli",
                "provider": "generic_json",
                "endpoint": "https://api.example.org/v1/facts",
                "replay_fixture_path": str(generic_file),
                "rights_declaration": "Local test replay",
            }
        )
    )
    proc = subprocess.run(  # noqa: S603 — fixed Python module CLI test
        [sys.executable, "-m", "platform_ingestion.cli", "connect", "--config", str(cfg_file)],
        env={"INGESTION_ROOT": str(tmp_path / "cli_ing")},
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(proc.stdout)
    assert out["inserted"] == 1
    assert out["connector_id"] == "generic_cli"


def test_connector_http_errors_and_header_auth(tmp_path):
    store = Ingestor(tmp_path / "ing", clock=lambda: "2026-12-04T12:00:00Z")
    clock, sleep, _ = _clock_and_sleep()

    def failing_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("x-api-key") == "header-secret"
        return httpx.Response(503)

    with pytest.raises(ComponentError):
        run_connector(
            store,
            {
                "connector_id": "hdr_fail",
                "provider": "generic_json",
                "endpoint": "https://api.example.org/data",
                "auth_secret_alias": "my_api",
                "auth_header": "X-API-Key",
                "max_retries": 1,
                "rights_declaration": "test",
            },
            transport=httpx.MockTransport(failing_handler),
            secrets={"my_api": "header-secret"},
            clock=clock,
            sleep=sleep,
        )

    def client_error(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    with pytest.raises(ComponentError):
        run_connector(
            store,
            {
                "connector_id": "not_found",
                "provider": "generic_json",
                "endpoint": "https://api.example.org/missing",
                "rights_declaration": "test",
            },
            transport=httpx.MockTransport(client_error),
            clock=clock,
            sleep=sleep,
        )

    def transport_error(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("network down", request=request)

    with pytest.raises(ComponentError):
        run_connector(
            store,
            {
                "connector_id": "net_down",
                "provider": "generic_json",
                "endpoint": "https://api.example.org/down",
                "max_retries": 1,
                "rights_declaration": "test",
            },
            transport=httpx.MockTransport(transport_error),
            clock=clock,
            sleep=sleep,
        )

    # Empty valid payload & error branches for provider normalizers
    empty_file = tmp_path / "empty.json"
    empty_file.write_text("[]")
    empty_res = run_connector(
        store,
        {
            "connector_id": "empty_gen",
            "provider": "generic_json",
            "endpoint": "https://api.example.org/empty",
            "replay_fixture_path": str(empty_file),
            "rights_declaration": "test",
        },
    )
    assert empty_res["inserted"] == 0

    bad_fred = tmp_path / "bad_fred.json"
    bad_fred.write_text("{}")
    with pytest.raises(ComponentError):
        run_connector(
            store,
            {
                "connector_id": "bad_fred",
                "provider": "fred",
                "endpoint": "https://api.stlouisfed.org/fred",
                "replay_fixture_path": str(bad_fred),
                "rights_declaration": "test",
            },
        )

    bad_yahoo = tmp_path / "bad_yahoo.json"
    bad_yahoo.write_text("{}")
    with pytest.raises(ComponentError):
        run_connector(
            store,
            {
                "connector_id": "bad_yahoo",
                "provider": "yahoo_finance",
                "endpoint": "https://query1.finance.yahoo.com/v8/finance/chart/AAPL",
                "replay_fixture_path": str(bad_yahoo),
                "rights_declaration": "test",
            },
        )

    bad_av = tmp_path / "bad_av.json"
    bad_av.write_text("{}")
    with pytest.raises(ComponentError):
        run_connector(
            store,
            {
                "connector_id": "bad_av",
                "provider": "alpha_vantage",
                "endpoint": "https://www.alphavantage.co/query",
                "replay_fixture_path": str(bad_av),
                "rights_declaration": "test",
            },
        )
