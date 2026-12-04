import argparse
import os
import sqlite3

import duckdb

from .common import canonical, read_json
from .lake import Lakehouse


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["append", "query", "snapshots", "compact", "orphans"])
    p.add_argument("--dataset", default="facts")
    p.add_argument("--file")
    p.add_argument("--version", type=int)
    p.add_argument("--source")
    p.add_argument("--limit", type=int, default=1000)
    a = p.parse_args()
    try:
        lake = Lakehouse(os.environ.get("LAKEHOUSE_ROOT", ".local/lakehouse"))
        if a.command == "append":
            result = lake.commit(a.dataset, read_json(a.file))
        elif a.command == "query":
            result = lake.query(a.dataset, version=a.version, source=a.source, limit=a.limit)
        elif a.command == "orphans":
            result = lake.orphans()
        else:
            result = getattr(lake, a.command)(a.dataset)
        print(canonical(result))
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error, duckdb.Error):
        p.exit(2, '{"error":"Invalid lakehouse input or snapshot integrity failure"}\n')
