import argparse
import os
import sqlite3

import duckdb

from .common import canonical, read_json
from .features import build_feature_store, run_read_only_sql
from .lake import Lakehouse


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "command",
        choices=["append", "query", "snapshots", "compact", "orphans", "features", "sql"],
    )
    p.add_argument("--dataset", default="facts")
    p.add_argument("--file")
    p.add_argument("--version", type=int)
    p.add_argument("--source")
    p.add_argument("--limit", type=int, default=1000)
    p.add_argument("--where")
    a = p.parse_args()
    try:
        lake = Lakehouse(os.environ.get("LAKEHOUSE_ROOT", ".local/lakehouse"))
        if a.command == "append":
            result = lake.commit(a.dataset, read_json(a.file))
        elif a.command == "query":
            result = lake.query(a.dataset, version=a.version, source=a.source, limit=a.limit)
        elif a.command == "orphans":
            result = lake.orphans()
        elif a.command == "features":
            cfg = read_json(a.file) if a.file else {}
            result = build_feature_store(lake, a.dataset, version=a.version, **cfg)
        elif a.command == "sql":
            result = run_read_only_sql(
                lake, a.dataset, where_clause=a.where, version=a.version, limit=a.limit
            )
        else:
            result = getattr(lake, a.command)(a.dataset)
        print(canonical(result))
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error, duckdb.Error):
        p.exit(2, '{"error":"Invalid lakehouse input or snapshot integrity failure"}\n')


if __name__ == "__main__":
    main()
