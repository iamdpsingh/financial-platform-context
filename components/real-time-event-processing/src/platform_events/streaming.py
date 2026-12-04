"""Live WebSocket/SSE stream ingestion and sliding event-time window analytics."""

import asyncio
import json
import os
import re
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import httpx
import websockets
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .broker import Broker, Event, Name, exact, micros
from .common import ComponentError, sha, stamp

STREAM_CHECKPOINT_SCHEMA = """
CREATE TABLE IF NOT EXISTS stream_checkpoints(
    stream_id TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    last_event_id TEXT,
    messages_published INTEGER NOT NULL,
    updated_at REAL NOT NULL
);
"""
SECRET_ENV_PREFIX = "STREAM_SECRET_"  # noqa: S105 — environment prefix, not a credential


class StreamSourceConfig(BaseModel):
    """Strict live/replay stream source configuration."""

    model_config = ConfigDict(extra="forbid")
    stream_id: Name
    transport: Literal["websocket", "sse", "replay"]
    endpoint: str = Field(min_length=5, max_length=2048)
    topic: Name
    provider: str = Field(default="market_stream", min_length=1, max_length=64)
    allowed_hosts: list[str] = Field(default_factory=list, max_length=32)
    auth_secret_alias: Name | None = None
    auth_header: str = Field(default="Authorization", min_length=1, max_length=64)
    max_messages: int = Field(default=100, ge=1, le=50_000)
    max_reconnects: int = Field(default=2, ge=0, le=5)
    timeout_seconds: float = Field(default=5.0, gt=0.0, le=30.0)
    replay_path: str | None = Field(default=None, min_length=1, max_length=1024)

    @model_validator(mode="after")
    def validate_stream(self):
        parsed = urlsplit(self.endpoint)
        if self.transport == "websocket":
            if parsed.scheme not in {"wss", "ws"} or not parsed.hostname:
                raise ComponentError("WebSocket transport requires ws:// or wss:// URL")
            if parsed.scheme == "ws" and parsed.hostname not in {"127.0.0.1", "::1", "localhost"}:
                raise ComponentError("Plain ws:// is restricted to loopback hosts")
        elif self.transport == "sse":
            if parsed.scheme not in {"https", "http"} or not parsed.hostname:
                raise ComponentError("SSE transport requires http(s):// URL")
            if parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "::1", "localhost"}:
                raise ComponentError("Plain http:// is restricted to loopback hosts")
        elif self.replay_path is None:
            raise ComponentError("replay transport requires replay_path")
        if parsed.username or parsed.password or parsed.fragment:
            raise ComponentError("Embedded credentials and fragments are forbidden")
        if self.allowed_hosts and parsed.hostname not in set(self.allowed_hosts):
            raise ComponentError("Stream host is not in allowed_hosts")
        return self


def _resolve_secret(alias: str, secrets: dict[str, str] | None = None) -> str:
    if secrets and alias in secrets and secrets[alias]:
        return secrets[alias]
    env_key = SECRET_ENV_PREFIX + re.sub(r"[^A-Z0-9_]", "_", alias.upper())
    val = os.environ.get(env_key, "")
    if not val:
        raise ComponentError(f"Missing stream secret '{alias}'")
    return val


def normalize_stream_message(
    raw_text: str,
    *,
    provider: str,
    default_time: str | None = None,
) -> dict:
    """Wrap raw JSON tick/quote/news messages into a CloudEvents 1.0 Event dict."""
    payload = json.loads(raw_text, parse_float=str)
    if not isinstance(payload, dict):
        raise ComponentError("Stream message must decode to JSON object")
    if payload.get("specversion") == "1.0" and "data" in payload:
        return Event.model_validate(payload).model_dump()
    event_id = str(payload.get("id") or payload.get("seq") or sha(payload)[:24])
    symbol = str(payload.get("symbol") or payload.get("partitionkey") or "default")
    ts_raw = (
        payload.get("time") or payload.get("timestamp") or payload.get("event_time") or default_time
    )
    if ts_raw is None:
        raise ComponentError("Stream message missing timestamp")
    event_time = stamp(ts_raw)
    event_type = str(payload.get("type") or f"finplatform.{provider}.tick.v1")
    return Event(
        id=event_id,
        source=f"urn:finplatform:{provider}",
        type=event_type,
        time=event_time,
        subject=symbol,
        partitionkey=symbol,
        data=payload,
    ).model_dump()


def _record_checkpoint(broker: Broker, stream_id: str, topic: str, last_id: str | None, count: int):
    with broker.db.transaction() as db:
        db.execute(STREAM_CHECKPOINT_SCHEMA)
        db.execute(
            "INSERT INTO stream_checkpoints VALUES (?,?,?,?,?) "
            "ON CONFLICT(stream_id) DO UPDATE SET last_event_id=excluded.last_event_id,"
            "messages_published=stream_checkpoints.messages_published + excluded.messages_published,"
            "updated_at=excluded.updated_at",
            (stream_id, topic, last_id, count, broker._now()),
        )


def _publish_messages(broker: Broker, config: StreamSourceConfig, raw_messages: list[str]) -> dict:
    events = [
        normalize_stream_message(msg, provider=config.provider)
        for msg in raw_messages[: config.max_messages]
    ]
    receipts = broker.publish(config.topic, events) if events else []
    accepted = sum(1 for r in receipts if not r["duplicate"])
    duplicates = sum(1 for r in receipts if r["duplicate"])
    last_id = events[-1]["id"] if events else None
    _record_checkpoint(broker, config.stream_id, config.topic, last_id, accepted)
    return {
        "stream_id": config.stream_id,
        "topic": config.topic,
        "transport": config.transport,
        "received": len(events),
        "accepted": accepted,
        "duplicates": duplicates,
        "last_event_id": last_id,
    }


async def ingest_websocket_stream(
    broker: Broker,
    config_data: dict,
    *,
    secrets: dict[str, str] | None = None,
) -> dict:
    """Connect to a WebSocket feed (wss:// or loopback ws://), ingest up to max_messages, and checkpoint."""
    config = StreamSourceConfig.model_validate(config_data)
    if config.transport != "websocket":
        raise ComponentError("Expected websocket transport")
    headers = {}
    if config.auth_secret_alias is not None:
        headers[config.auth_header] = _resolve_secret(config.auth_secret_alias, secrets)
    collected: list[str] = []
    for attempt in range(config.max_reconnects + 1):
        try:
            async with websockets.connect(
                config.endpoint,
                additional_headers=headers or None,
                open_timeout=config.timeout_seconds,
                close_timeout=config.timeout_seconds,
            ) as ws:
                while len(collected) < config.max_messages:
                    try:
                        msg = await asyncio.wait_for(ws.recv(), timeout=config.timeout_seconds)
                    except (TimeoutError, websockets.ConnectionClosed):
                        break
                    if isinstance(msg, bytes):
                        msg = msg.decode("utf-8")
                    collected.append(msg)
                break
        except (OSError, websockets.WebSocketException) as exc:
            if attempt >= config.max_reconnects:
                raise ComponentError("WebSocket stream connection failed") from exc
            await asyncio.sleep(min(2.0, 0.25 * (2**attempt)))
    return _publish_messages(broker, config, collected)


def ingest_sse_stream(
    broker: Broker,
    config_data: dict,
    *,
    transport=None,
    secrets: dict[str, str] | None = None,
) -> dict:
    """Read bounded Server-Sent Events (SSE) stream and publish CloudEvents into Broker."""
    config = StreamSourceConfig.model_validate(config_data)
    if config.transport != "sse":
        raise ComponentError("Expected sse transport")
    headers = {"Accept": "text/event-stream"}
    if config.auth_secret_alias is not None:
        headers[config.auth_header] = _resolve_secret(config.auth_secret_alias, secrets)
    client_kwargs = {
        "follow_redirects": False,
        "trust_env": False,
        "timeout": config.timeout_seconds,
    }
    if transport is not None:
        client_kwargs["transport"] = transport
    collected: list[str] = []
    with (
        httpx.Client(**client_kwargs) as client,
        client.stream("GET", config.endpoint, headers=headers) as resp,
    ):
        if resp.status_code >= 400:
            raise ComponentError(f"SSE HTTP {resp.status_code}")
        for line in resp.iter_lines():
            if line.startswith("data:"):
                payload = line[5:].strip()
                if payload and payload != "[DONE]":
                    collected.append(payload)
                    if len(collected) >= config.max_messages:
                        break
    return _publish_messages(broker, config, collected)


def ingest_stream(
    broker: Broker,
    config_data: dict,
    *,
    transport=None,
    secrets: dict[str, str] | None = None,
) -> dict:
    """Dispatch replay, SSE, or WebSocket stream ingestion."""
    config = StreamSourceConfig.model_validate(config_data)
    if config.transport == "replay":
        raw_lines = [
            line.strip()
            for line in Path(config.replay_path).read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        return _publish_messages(broker, config, raw_lines)
    if config.transport == "sse":
        return ingest_sse_stream(broker, config_data, transport=transport, secrets=secrets)
    return asyncio.run(ingest_websocket_stream(broker, config_data, secrets=secrets))


def compute_sliding_windows(
    broker: Broker,
    *,
    topic: str,
    key_field: str,
    price_field: str,
    size_field: str | None = None,
    window_seconds: int = 60,
    slide_seconds: int = 30,
    allowed_lateness_seconds: int = 10,
) -> list[dict]:
    """Compute exact-Decimal sliding event-time windows with watermark late-event rejection."""
    if window_seconds < 1 or slide_seconds < 1 or allowed_lateness_seconds < 0:
        raise ComponentError("Invalid sliding window parameters")
    with broker.db.transaction() as db:
        rows = db.execute(
            "SELECT body FROM events WHERE topic=? ORDER BY partition, offset", (topic,)
        ).fetchall()
    win_us = window_seconds * 1_000_000
    slide_us = slide_seconds * 1_000_000
    late_us = allowed_lateness_seconds * 1_000_000
    watermark_us = 0
    buckets: dict[tuple[str, int], dict] = {}
    late_dropped = 0
    with localcontext() as ctx:
        ctx.prec = 80
        for row in rows:
            event = json.loads(row[0])
            ts_us = micros(event["time"])
            if ts_us + late_us < watermark_us:
                late_dropped += 1
                continue
            if ts_us > watermark_us:
                watermark_us = ts_us
            data = event.get("data", {})
            if key_field not in data or price_field not in data:
                continue
            key = str(data[key_field])
            price = exact(data[price_field])
            qty = exact(data[size_field]) if size_field and size_field in data else Decimal("1")
            if qty <= 0:
                raise ComponentError("Window quantity must be positive")
            first_start = ((ts_us - win_us + slide_us) // slide_us) * slide_us
            for start_us in range(max(0, first_start), ts_us + 1, slide_us):
                if start_us <= ts_us < start_us + win_us:
                    b = buckets.setdefault(
                        (key, start_us),
                        {
                            "key": key,
                            "start_us": start_us,
                            "end_us": start_us + win_us,
                            "count": 0,
                            "volume": Decimal("0"),
                            "notional": Decimal("0"),
                            "min_price": price,
                            "max_price": price,
                        },
                    )
                    b["count"] += 1
                    b["volume"] += qty
                    b["notional"] += price * qty
                    b["min_price"] = min(b["min_price"], price)
                    b["max_price"] = max(b["max_price"], price)
        out = []
        for (key, start_us), b in sorted(buckets.items()):
            vwap = b["notional"] / b["volume"]
            out.append(
                {
                    "key": key,
                    "start_us": start_us,
                    "end_us": b["end_us"],
                    "count": b["count"],
                    "volume": str(b["volume"].normalize()),
                    "notional": str(b["notional"].normalize()),
                    "vwap": str(vwap.quantize(Decimal("0.000001"))),
                    "min_price": str(b["min_price"].normalize()),
                    "max_price": str(b["max_price"].normalize()),
                    "late_dropped": late_dropped,
                }
            )
    return out
