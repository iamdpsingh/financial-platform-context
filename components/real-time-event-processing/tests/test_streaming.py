"""Tests for live WebSocket/SSE stream ingestion, replay, and sliding event-time windows."""

import asyncio
import json
import subprocess
import sys

import httpx
import pytest
import websockets

from platform_events.broker import Broker
from platform_events.common import ComponentError
from platform_events.streaming import compute_sliding_windows, ingest_stream


def test_real_loopback_websocket_stream_ingestion(tmp_path):
    broker = Broker(tmp_path / "events.db", clock=lambda: 1000.0)
    broker.topic("ticks", 2, 100)

    async def serve_and_ingest():
        received_headers = {}

        async def handler(ws):
            received_headers.update(dict(ws.request.headers))
            await ws.send(
                json.dumps(
                    {
                        "id": "t1",
                        "symbol": "AAPL",
                        "price": "190.50",
                        "size": "10",
                        "time": "2026-12-04T10:00:00Z",
                    }
                )
            )
            await ws.send(
                json.dumps(
                    {
                        "id": "t2",
                        "symbol": "AAPL",
                        "price": "191.50",
                        "size": "30",
                        "time": "2026-12-04T10:00:20Z",
                    }
                )
            )

        async with websockets.serve(handler, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            from platform_events.streaming import ingest_websocket_stream

            res = await ingest_websocket_stream(
                broker,
                {
                    "stream_id": "ws_ticks",
                    "transport": "websocket",
                    "endpoint": f"ws://127.0.0.1:{port}/stream",
                    "topic": "ticks",
                    "provider": "alpaca",
                    "auth_secret_alias": "ws_key",
                    "max_messages": 2,
                },
                secrets={"ws_key": "Bearer tok-123"},
            )
            assert received_headers.get("authorization") == "Bearer tok-123"
            return res

    res = asyncio.run(serve_and_ingest())
    assert res["accepted"] == 2
    assert res["last_event_id"] == "t2"

    windows = compute_sliding_windows(
        broker,
        topic="ticks",
        key_field="symbol",
        price_field="price",
        size_field="size",
        window_seconds=60,
        slide_seconds=30,
    )
    assert windows
    # VWAP = (190.50*10 + 191.50*30) / 40 = 191.25
    assert any(w["vwap"] == "191.250000" and w["count"] == 2 for w in windows)


def test_sse_stream_ingestion_and_errors(tmp_path):
    broker = Broker(tmp_path / "events.db", clock=lambda: 1000.0)
    broker.topic("macro", 1, 100)

    def sse_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("x-token") == "sse-secret"
        body = (
            'data: {"id":"m1","symbol":"US10Y","price":"4.10","time":"2026-12-04T10:00:00Z"}\n\n'
            'data: {"id":"m2","symbol":"US10Y","price":"4.20","time":"2026-12-04T10:01:00Z"}\n\n'
            'data: {"id":"m0","symbol":"US10Y","price":"4.00","time":"2026-12-04T09:50:00Z"}\n\n'
            "data: [DONE]\n\n"
        )
        return httpx.Response(200, content=body.encode("utf-8"))

    res = ingest_stream(
        broker,
        {
            "stream_id": "sse_macro",
            "transport": "sse",
            "endpoint": "https://stream.example.org/events",
            "topic": "macro",
            "auth_secret_alias": "sse_key",
            "auth_header": "X-Token",
            "max_messages": 5,
        },
        transport=httpx.MockTransport(sse_handler),
        secrets={"sse_key": "sse-secret"},
    )
    assert res["accepted"] == 3

    # Watermark late event m0 (09:50 vs watermark 10:01 with 10s lateness) should be dropped
    windows = compute_sliding_windows(
        broker,
        topic="macro",
        key_field="symbol",
        price_field="price",
        window_seconds=60,
        slide_seconds=60,
        allowed_lateness_seconds=10,
    )
    assert all(w["late_dropped"] == 1 for w in windows)

    def fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401)

    with pytest.raises(ComponentError):
        ingest_stream(
            broker,
            {
                "stream_id": "sse_fail",
                "transport": "sse",
                "endpoint": "https://stream.example.org/events",
                "topic": "macro",
            },
            transport=httpx.MockTransport(fail_handler),
        )


def test_replay_stream_cli_and_security_validation(tmp_path):
    replay_file = tmp_path / "ticks.ndjson"
    replay_file.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "r1",
                        "symbol": "SPY",
                        "price": "590.00",
                        "size": "5",
                        "time": "2026-12-04T10:00:00Z",
                    }
                ),
                json.dumps(
                    {
                        "id": "r2",
                        "symbol": "SPY",
                        "price": "592.00",
                        "size": "5",
                        "time": "2026-12-04T10:00:10Z",
                    }
                ),
            ]
        )
    )
    db_path = tmp_path / "cli_events.db"
    env = {"EVENT_DATABASE": str(db_path)}
    subprocess.run(  # noqa: S603 — fixed Python module CLI test
        [sys.executable, "-m", "platform_events.cli", "topic", "--topic", "equities"],
        env=env,
        check=True,
        capture_output=True,
    )
    cfg = tmp_path / "stream.json"
    cfg.write_text(
        json.dumps(
            {
                "stream_id": "spy_replay",
                "transport": "replay",
                "endpoint": "https://replay.local/stream",
                "topic": "equities",
                "replay_path": str(replay_file),
            }
        )
    )
    out = subprocess.run(  # noqa: S603 — fixed Python module CLI test
        [sys.executable, "-m", "platform_events.cli", "stream-ingest", "--file", str(cfg)],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(out.stdout)["accepted"] == 2

    win_cfg = tmp_path / "win.json"
    win_cfg.write_text(
        json.dumps(
            {
                "topic": "equities",
                "key_field": "symbol",
                "price_field": "price",
                "size_field": "size",
                "window_seconds": 30,
                "slide_seconds": 30,
            }
        )
    )
    w_out = subprocess.run(  # noqa: S603 — fixed Python module CLI test
        [
            sys.executable,
            "-m",
            "platform_events.cli",
            "window-analytics",
            "--file",
            str(win_cfg),
        ],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(w_out.stdout)[0]["vwap"] == "591.000000"

    broker = Broker(tmp_path / "sec.db", clock=lambda: 1000.0)
    with pytest.raises(ValueError):
        ingest_stream(
            broker,
            {
                "stream_id": "bad_ws",
                "transport": "websocket",
                "endpoint": "ws://evil.example/ws",
                "topic": "equities",
            },
        )
    with pytest.raises(ValueError):
        ingest_stream(
            broker,
            {
                "stream_id": "bad_sse",
                "transport": "sse",
                "endpoint": "http://evil.example/sse",
                "topic": "equities",
            },
        )
    with pytest.raises(ValueError):
        ingest_stream(
            broker,
            {
                "stream_id": "bad_replay",
                "transport": "replay",
                "endpoint": "https://replay.local/stream",
                "topic": "equities",
            },
        )
    with pytest.raises(ValueError):
        ingest_stream(
            broker,
            {
                "stream_id": "bad_allow",
                "transport": "sse",
                "endpoint": "https://other.example/sse",
                "allowed_hosts": ["trusted.example"],
                "topic": "equities",
            },
        )
    with pytest.raises(ComponentError):
        ingest_stream(
            broker,
            {
                "stream_id": "missing_secret_sse",
                "transport": "sse",
                "endpoint": "https://trusted.example/sse",
                "auth_secret_alias": "missing_tok",
                "topic": "equities",
            },
        )
    with pytest.raises(ComponentError):
        compute_sliding_windows(
            broker,
            topic="equities",
            key_field="symbol",
            price_field="price",
            window_seconds=0,
        )

    from platform_events.streaming import normalize_stream_message

    ce = normalize_stream_message(
        json.dumps(
            {
                "specversion": "1.0",
                "id": "ce-1",
                "source": "urn:finplatform:test",
                "type": "finplatform.test.v1",
                "time": "2026-12-04T10:00:00Z",
                "partitionkey": "AAPL",
                "data": {"symbol": "AAPL"},
            }
        ),
        provider="test",
    )
    assert ce["id"] == "ce-1"
    with pytest.raises(ComponentError):
        normalize_stream_message("[1,2]", provider="test")
    with pytest.raises(ComponentError):
        normalize_stream_message('{"symbol":"AAPL"}', provider="test")

    # WebSocket reconnect exhaustion
    with pytest.raises(ComponentError):
        ingest_stream(
            broker,
            {
                "stream_id": "ws_down",
                "transport": "websocket",
                "endpoint": "ws://127.0.0.1:1/ws",
                "topic": "equities",
                "max_reconnects": 0,
                "timeout_seconds": 0.2,
            },
        )
