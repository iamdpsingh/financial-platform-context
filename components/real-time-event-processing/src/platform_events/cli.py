import argparse
import os
import sqlite3

from .broker import Broker, captured_event
from .common import canonical, read_json
from .streaming import compute_sliding_windows, ingest_stream


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "command",
        choices=[
            "topic",
            "publish",
            "capture",
            "group",
            "claim",
            "ack",
            "nack",
            "reduce",
            "inspect",
            "stream-ingest",
            "window-analytics",
        ],
    )
    p.add_argument("--topic", default="facts")
    p.add_argument("--group", default="processor")
    p.add_argument("--worker", default="local-worker")
    p.add_argument("--file")
    p.add_argument("--partitions", type=int, default=1)
    p.add_argument("--capacity", type=int, default=10_000)
    p.add_argument("--kind", default="cursors")
    p.add_argument("--start", default="earliest")
    a = p.parse_args()
    try:
        broker = Broker(os.environ.get("EVENT_DATABASE", ".local/events.db"))
        if a.command == "topic":
            broker.topic(a.topic, a.partitions, a.capacity)
            result = {"created": True}
        elif a.command in {"publish", "capture"}:
            rows = read_json(a.file)
            result = broker.publish(
                a.topic, [captured_event(r) for r in rows] if a.command == "capture" else rows
            )
        elif a.command == "group":
            broker.group(a.topic, a.group, a.start)
            result = {"created": True}
        elif a.command == "claim":
            result = broker.claim(a.topic, a.group, a.worker)
        elif a.command in {"ack", "nack"}:
            getattr(broker, a.command)(read_json(a.file))
            result = {"completed": True}
        elif a.command == "reduce":
            config = read_json(a.file)
            receipts = broker.claim(a.topic, a.group, a.worker)
            result = [broker.reduce_sum(r, **config) for r in receipts]
        elif a.command == "stream-ingest":
            result = ingest_stream(broker, read_json(a.file))
        elif a.command == "window-analytics":
            cfg = read_json(a.file)
            result = compute_sliding_windows(broker, **cfg)
        else:
            result = broker.inspect(a.kind, a.topic, a.group)
        print(canonical(result))
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error, RecursionError):
        p.exit(2, '{"error":"Invalid event operation, stale lease or broker unavailable"}\n')


if __name__ == "__main__":
    main()
