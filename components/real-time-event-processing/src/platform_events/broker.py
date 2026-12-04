"""Persistent partitioned event log with fenced leases and transactional window sums."""

import json
import math
import re
import secrets
import time
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation, localcontext
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from .captured import Record
from .common import ComponentError, Database, canonical, sha, stamp

Name = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]
SCHEMA = """
CREATE TABLE topics(name TEXT PRIMARY KEY,partitions INTEGER,capacity INTEGER,max_attempts INTEGER);
CREATE TABLE events(topic TEXT,partition INTEGER,offset INTEGER,source TEXT,event_id TEXT,body TEXT,digest TEXT,PRIMARY KEY(topic,partition,offset),UNIQUE(topic,source,event_id));
CREATE TABLE cursors(topic TEXT,group_name TEXT,partition INTEGER,next_offset INTEGER,token TEXT,worker TEXT,expires REAL,retry_at REAL,PRIMARY KEY(topic,group_name,partition));
CREATE TABLE attempts(topic TEXT,group_name TEXT,partition INTEGER,offset INTEGER,count INTEGER,PRIMARY KEY(topic,group_name,partition,offset));
CREATE TABLE dead_letters(id INTEGER PRIMARY KEY,topic TEXT,group_name TEXT,partition INTEGER,offset INTEGER,reason TEXT);
CREATE TABLE reducers(topic TEXT,group_name TEXT,config TEXT,PRIMARY KEY(topic,group_name));
CREATE TABLE progress(topic TEXT,group_name TEXT,partition INTEGER,max_us INTEGER,PRIMARY KEY(topic,group_name,partition));
CREATE TABLE windows(topic TEXT,group_name TEXT,partition INTEGER,key TEXT,start_us INTEGER,width INTEGER,count INTEGER,total TEXT,PRIMARY KEY(topic,group_name,partition,key,start_us));
"""


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")
    specversion: Literal["1.0"] = "1.0"
    id: str = Field(min_length=1, max_length=128)
    source: str = Field(min_length=1, max_length=256)
    type: str = Field(min_length=1, max_length=128)
    time: str
    datacontenttype: Literal["application/json"] = "application/json"
    subject: str | None = Field(default=None, max_length=256)
    partitionkey: str = Field(min_length=1, max_length=256)
    data: dict

    @field_validator("time", mode="before")
    @classmethod
    def utc_time(cls, value):
        return stamp(value)

    @model_validator(mode="after")
    def valid(self):
        if not urlsplit(self.source).scheme or any(
            ord(c) < 32
            for value in [self.id, self.source, self.type, self.partitionkey, self.subject or ""]
            for c in value
        ):
            raise ValueError("Invalid event context")
        if len(canonical(self.model_dump()).encode()) > 65_536:
            raise ValueError("Event exceeds 64 KiB")
        return self


def captured_event(value):
    record = Record.model_validate(value)
    return Event(
        id=record.record_id,
        source=f"urn:finplatform:{record.source}",
        type="finplatform.captured_fact.v1",
        time=record.event_time,
        subject=record.source_record_id,
        partitionkey=f"{record.source}:{record.source_record_id}",
        data=record.model_dump(),
    ).model_dump()


def micros(value):
    delta = datetime.fromisoformat(stamp(value).replace("Z", "+00:00")) - datetime(
        1970, 1, 1, tzinfo=UTC
    )
    return (delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds


def exact(value):
    if isinstance(value, (bool, float)) or not isinstance(value, (str, int, Decimal)):
        raise ComponentError("Decimal text/integer required")
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ComponentError("Invalid decimal text") from exc
    if (
        not number.is_finite()
        or len(number.as_tuple().digits) > 38
        or abs(number.as_tuple().exponent) > 18
    ):
        raise ComponentError("Invalid bounded decimal")
    return number


class LeaseLost(ComponentError):
    pass


class Broker:
    def __init__(self, path=".local/events.db", *, clock=time.time):
        self.db = Database(path, 69, SCHEMA)
        self.clock = clock

    def _now(self):
        value = self.clock()
        if (
            isinstance(value, bool)
            or not isinstance(value, (float, int))
            or abs(value) > 1e15
            or not math.isfinite(value)
        ):
            raise ComponentError("Invalid lease clock")
        return float(value)

    def topic(self, name, partitions=1, capacity=10_000, max_attempts=3):
        if (
            not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", name)
            or not 1 <= partitions <= 32
            or not 1 <= capacity <= 100_000
            or not 1 <= max_attempts <= 10
        ):
            raise ComponentError("Invalid topic configuration")
        values = (name, partitions, capacity, max_attempts)
        with self.db.transaction() as db:
            row = db.execute("SELECT * FROM topics WHERE name=?", (name,)).fetchone()
            if row and tuple(row) != values:
                raise ComponentError("Topic definition is immutable")
            db.execute("INSERT OR IGNORE INTO topics VALUES (?,?,?,?)", values)

    def publish(self, topic, events):
        if not isinstance(events, list) or not 1 <= len(events) <= 1000:
            raise ComponentError("Publish batch must contain 1–1000 events")
        parsed = [Event.model_validate(e) for e in events]
        receipts = []
        with self.db.transaction() as db:
            config = db.execute("SELECT * FROM topics WHERE name=?", (topic,)).fetchone()
            if not config:
                raise ComponentError("Topic not found")
            for event in parsed:
                body = canonical(event.model_dump(exclude_none=True))
                digest = sha(body.encode())
                existing = db.execute(
                    "SELECT partition,offset,digest FROM events WHERE topic=? AND source=? AND event_id=?",
                    (topic, event.source, event.id),
                ).fetchone()
                if existing:
                    if existing["digest"] != digest:
                        raise ComponentError("Conflicting event retry")
                    receipts.append(
                        {
                            "partition": existing["partition"],
                            "offset": existing["offset"],
                            "duplicate": True,
                        }
                    )
                    continue
                if (
                    db.execute("SELECT COUNT(*) FROM events WHERE topic=?", (topic,)).fetchone()[0]
                    >= config["capacity"]
                ):
                    raise ComponentError("Topic is full; producer backpressure")
                partition = int(sha(event.partitionkey.encode()), 16) % config["partitions"]
                offset = db.execute(
                    "SELECT COALESCE(MAX(offset)+1,0) FROM events WHERE topic=? AND partition=?",
                    (topic, partition),
                ).fetchone()[0]
                db.execute(
                    "INSERT INTO events VALUES (?,?,?,?,?,?,?)",
                    (topic, partition, offset, event.source, event.id, body, digest),
                )
                receipts.append({"partition": partition, "offset": offset, "duplicate": False})
        return receipts

    def group(self, topic, name, start="earliest"):
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", name) or start not in {"earliest", "latest"}:
            raise ComponentError("Invalid consumer group")
        with self.db.transaction() as db:
            config = db.execute("SELECT * FROM topics WHERE name=?", (topic,)).fetchone()
            if not config:
                raise ComponentError("Topic not found")
            if db.execute(
                "SELECT 1 FROM cursors WHERE topic=? AND group_name=?", (topic, name)
            ).fetchone():
                raise ComponentError("Consumer group already exists")
            for partition in range(config["partitions"]):
                offset = (
                    0
                    if start == "earliest"
                    else db.execute(
                        "SELECT COALESCE(MAX(offset)+1,0) FROM events WHERE topic=? AND partition=?",
                        (topic, partition),
                    ).fetchone()[0]
                )
                db.execute(
                    "INSERT INTO cursors VALUES (?,?,?,?,NULL,NULL,0,0)",
                    (topic, name, partition, offset),
                )

    def _dead(self, db, cursor, reason):
        db.execute(
            "INSERT INTO dead_letters(topic,group_name,partition,offset,reason) VALUES (?,?,?,?,?)",
            (
                cursor["topic"],
                cursor["group_name"],
                cursor["partition"],
                cursor["next_offset"],
                reason,
            ),
        )
        self._advance(db, cursor)

    def _advance(self, db, cursor):
        db.execute(
            "UPDATE cursors SET next_offset=next_offset+1,token=NULL,worker=NULL,expires=0,retry_at=0 WHERE topic=? AND group_name=? AND partition=?",
            (cursor["topic"], cursor["group_name"], cursor["partition"]),
        )
        db.execute(
            "DELETE FROM attempts WHERE topic=? AND group_name=? AND partition=? AND offset=?",
            (cursor["topic"], cursor["group_name"], cursor["partition"], cursor["next_offset"]),
        )

    def claim(self, topic, group, worker, *, limit=32, lease_seconds=30):
        if (
            not isinstance(worker, str)
            or not 1 <= len(worker) <= 64
            or not 1 <= limit <= 32
            or not 0 < lease_seconds <= 300
        ):
            raise ComponentError("Invalid consumer lease request")
        now = self._now()
        result = []
        with self.db.transaction() as db:
            config = db.execute("SELECT max_attempts FROM topics WHERE name=?", (topic,)).fetchone()
            cursors = db.execute(
                "SELECT * FROM cursors WHERE topic=? AND group_name=? ORDER BY partition",
                (topic, group),
            ).fetchall()
            if not config or not cursors:
                raise ComponentError("Consumer group not found")
            for cursor in cursors:
                if len(result) >= limit:
                    break
                if cursor["expires"] > now or cursor["retry_at"] > now:
                    continue
                event = db.execute(
                    "SELECT * FROM events WHERE topic=? AND partition=? AND offset=?",
                    (topic, cursor["partition"], cursor["next_offset"]),
                ).fetchone()
                if not event:
                    continue
                attempts = db.execute(
                    "SELECT count FROM attempts WHERE topic=? AND group_name=? AND partition=? AND offset=?",
                    (topic, group, cursor["partition"], cursor["next_offset"]),
                ).fetchone()
                count = attempts[0] if attempts else 0
                if count >= config[0]:
                    self._dead(db, cursor, "attempts_exhausted")
                    continue
                body = Event.model_validate_json(event["body"]).model_dump()
                if sha(event["body"].encode()) != event["digest"]:
                    raise ComponentError("Stored event integrity failure")
                token = secrets.token_hex(16)
                db.execute(
                    "UPDATE cursors SET token=?,worker=?,expires=? WHERE topic=? AND group_name=? AND partition=?",
                    (token, worker, now + lease_seconds, topic, group, cursor["partition"]),
                )
                db.execute(
                    "INSERT INTO attempts VALUES (?,?,?,?,1) ON CONFLICT(topic,group_name,partition,offset) DO UPDATE SET count=count+1",
                    (topic, group, cursor["partition"], cursor["next_offset"]),
                )
                result.append(
                    {
                        "topic": topic,
                        "group": group,
                        "partition": cursor["partition"],
                        "offset": cursor["next_offset"],
                        "worker": worker,
                        "token": token,
                        "expires": now + lease_seconds,
                        "event": body,
                    }
                )
        return result

    def _lease(self, db, receipt):
        cursor = db.execute(
            "SELECT * FROM cursors WHERE topic=? AND group_name=? AND partition=?",
            (receipt["topic"], receipt["group"], receipt["partition"]),
        ).fetchone()
        if (
            not cursor
            or cursor["token"] != receipt["token"]
            or cursor["worker"] != receipt["worker"]
            or cursor["next_offset"] != receipt["offset"]
            or cursor["expires"] <= self._now()
        ):
            raise LeaseLost("Consumer lease is stale")
        return cursor

    def ack(self, receipt):
        with self.db.transaction() as db:
            self._advance(db, self._lease(db, receipt))

    def nack(self, receipt):
        with self.db.transaction() as db:
            cursor = self._lease(db, receipt)
            attempts = db.execute(
                "SELECT count FROM attempts WHERE topic=? AND group_name=? AND partition=? AND offset=?",
                (receipt["topic"], receipt["group"], receipt["partition"], receipt["offset"]),
            ).fetchone()[0]
            maximum = db.execute(
                "SELECT max_attempts FROM topics WHERE name=?", (receipt["topic"],)
            ).fetchone()[0]
            if attempts >= maximum:
                self._dead(db, cursor, "handler_failed")
            else:
                db.execute(
                    "UPDATE cursors SET token=NULL,worker=NULL,expires=0,retry_at=? WHERE topic=? AND group_name=? AND partition=?",
                    (
                        self._now() + min(30, 0.1 * 2 ** (attempts - 1)),
                        receipt["topic"],
                        receipt["group"],
                        receipt["partition"],
                    ),
                )

    def reduce_sum(
        self, receipt, *, amount, keys, width_seconds=60, lateness_seconds=30, data_field=None
    ):
        if (
            not isinstance(keys, list)
            or not 1 <= len(keys) <= 8
            or len(set(keys)) != len(keys)
            or not isinstance(width_seconds, int)
            or not 1 <= width_seconds <= 86400
            or not isinstance(lateness_seconds, int)
            or not 0 <= lateness_seconds <= 86400
        ):
            raise ComponentError("Invalid window configuration")
        config = canonical(
            dict(
                amount=amount,
                keys=keys,
                width_seconds=width_seconds,
                lateness_seconds=lateness_seconds,
                data_field=data_field,
            )
        )
        topic, group, partition = receipt["topic"], receipt["group"], receipt["partition"]
        with self.db.transaction() as db:
            cursor = self._lease(db, receipt)
            row = db.execute(
                "SELECT body,digest FROM events WHERE topic=? AND partition=? AND offset=?",
                (topic, partition, receipt["offset"]),
            ).fetchone()
            if sha(row["body"].encode()) != row["digest"]:
                raise ComponentError("Stored event integrity failure")
            event = Event.model_validate_json(row["body"])
            payload = event.data if data_field is None else event.data[data_field]
            value = exact(payload[amount])
            key = canonical([payload[k] for k in keys])
            ts = micros(event.time)
            prior = db.execute(
                "SELECT config FROM reducers WHERE topic=? AND group_name=?", (topic, group)
            ).fetchone()
            if prior and prior[0] != config:
                raise ComponentError("Reducer configuration is immutable")
            db.execute("INSERT OR IGNORE INTO reducers VALUES (?,?,?)", (topic, group, config))
            progress = db.execute(
                "SELECT max_us FROM progress WHERE topic=? AND group_name=? AND partition=?",
                (topic, group, partition),
            ).fetchone()
            maximum = max(ts, progress[0]) if progress else ts
            watermark = maximum - lateness_seconds * 1_000_000
            if progress and ts < progress[0] - lateness_seconds * 1_000_000:
                self._dead(db, cursor, "late_event")
                return {"disposition": "late", "watermark_us": watermark}
            start = ts // (width_seconds * 1_000_000) * (width_seconds * 1_000_000)
            window = db.execute(
                "SELECT count,total FROM windows WHERE topic=? AND group_name=? AND partition=? AND key=? AND start_us=?",
                (topic, group, partition, key, start),
            ).fetchone()
            with localcontext() as context:
                context.prec = 80
                total = value + (Decimal(window["total"]) if window else Decimal(0))
            db.execute(
                "INSERT INTO windows VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(topic,group_name,partition,key,start_us) DO UPDATE SET count=excluded.count,total=excluded.total",
                (
                    topic,
                    group,
                    partition,
                    key,
                    start,
                    width_seconds,
                    (window["count"] if window else 0) + 1,
                    str(total),
                ),
            )
            db.execute(
                "INSERT INTO progress VALUES (?,?,?,?) ON CONFLICT(topic,group_name,partition) DO UPDATE SET max_us=excluded.max_us",
                (topic, group, partition, maximum),
            )
            self._advance(db, cursor)
            return {"disposition": "processed", "watermark_us": watermark, "total": str(total)}

    def inspect(self, kind="cursors", topic=None, group=None):
        if kind not in {"cursors", "dead_letters", "windows"}:
            raise ComponentError("Invalid broker query")
        with self.db.transaction() as db:
            rows = [
                dict(r)
                for r in db.execute(
                    {
                        "cursors": "SELECT * FROM cursors WHERE (? IS NULL OR topic=?) AND (? IS NULL OR group_name=?)",
                        "dead_letters": "SELECT * FROM dead_letters WHERE (? IS NULL OR topic=?) AND (? IS NULL OR group_name=?)",
                        "windows": "SELECT * FROM windows WHERE (? IS NULL OR topic=?) AND (? IS NULL OR group_name=?)",
                    }[kind],
                    (topic, topic, group, group),
                )
            ]  # noqa: S608 — table name allowlist
            for row in rows:
                row.pop("token", None)
                if kind == "windows":
                    progress = db.execute(
                        "SELECT max_us FROM progress WHERE topic=? AND group_name=? AND partition=?",
                        (row["topic"], row["group_name"], row["partition"]),
                    ).fetchone()
                    config = json.loads(
                        db.execute(
                            "SELECT config FROM reducers WHERE topic=? AND group_name=?",
                            (row["topic"], row["group_name"]),
                        ).fetchone()[0]
                    )
                    watermark = progress[0] - config["lateness_seconds"] * 1_000_000
                    row["closed"] = row["start_us"] + row["width"] * 1_000_000 <= watermark
            return rows
