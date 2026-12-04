"""Tests for Yahoo Finance and Alpha Vantage equity connectors."""

import json

import httpx
import pytest

from platform_equities.connectors import (
    alpha_vantage_to_request,
    fetch_market_json,
    yahoo_chart_to_request,
)
from platform_equities.engine import analyze


def test_yahoo_chart_with_actions_and_analyze(tmp_path):
    payload = {
        "chart": {
            "result": [
                {
                    "meta": {"symbol": "AAPL", "currency": "USD"},
                    "timestamp": [1733158800, 1733245200],  # 2024-12-02, 2024-12-03 UTC 17:00
                    "indicators": {
                        "quote": [
                            {
                                "open": [100.0, 102.0],
                                "high": [103.0, 105.0],
                                "low": [99.0, 101.0],
                                "close": [102.0, 104.0],
                                "volume": [1000, 1200],
                            }
                        ]
                    },
                    "events": {
                        "dividends": {"1733245200": {"amount": 1.0}},
                    },
                }
            ]
        }
    }
    replay = tmp_path / "yahoo.json"
    replay.write_text(json.dumps(payload))

    out = analyze(
        {
            "action": "fetch-and-analyze",
            "provider": "yahoo_finance",
            "url": "https://query1.finance.yahoo.com/v8/finance/chart/AAPL",
            "replay_path": str(replay),
            "sector": "Technology",
            "known_at": "2024-12-04T00:00:00Z",
        }
    )
    assert out["symbol"] == "AAPL"
    assert len(out["bars"]) == 2
    assert out["bars"][1]["gross_total_return"] is not None


def test_alpha_vantage_httpx_and_validation(monkeypatch):
    monkeypatch.setenv("AV_KEY", "demo-key")
    av_payload = {
        "Meta Data": {"2. Symbol": "MSFT"},
        "Time Series (Daily)": {
            "2026-12-01": {
                "1. open": "400.0",
                "2. high": "405.0",
                "3. low": "399.0",
                "4. close": "404.0",
                "5. volume": "5000",
            },
            "2026-12-02": {
                "1. open": "404.0",
                "2. high": "410.0",
                "3. low": "403.0",
                "4. close": "408.0",
                "5. volume": "6000",
            },
        },
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["apikey"] == "demo-key"
        return httpx.Response(200, json=av_payload)

    fetched = fetch_market_json(
        "https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol=MSFT",
        secret_env="AV_KEY",
        transport=httpx.MockTransport(handler),
    )
    req = alpha_vantage_to_request(fetched, known_at="2026-12-03T00:00:00Z")
    res = analyze(req)
    assert res["symbol"] == "MSFT"
    assert len(res["bars"]) == 2

    with pytest.raises(ValueError):
        fetch_market_json("https://evil.example/data")
    with pytest.raises(ValueError):
        fetch_market_json("https://www.alphavantage.co/query", secret_env="MISSING_AV_KEY")
    with pytest.raises(ValueError):
        yahoo_chart_to_request({}, known_at="2026-12-03T00:00:00Z")
    with pytest.raises(ValueError):
        alpha_vantage_to_request({}, known_at="2026-12-03T00:00:00Z")
    with pytest.raises(ValueError):
        analyze(
            {
                "action": "fetch-and-analyze",
                "provider": "unknown",
                "url": "https://query1.finance.yahoo.com/v8/finance/chart/AAPL",
                "payload": {},
                "known_at": "2026-12-03T00:00:00Z",
            }
        )
