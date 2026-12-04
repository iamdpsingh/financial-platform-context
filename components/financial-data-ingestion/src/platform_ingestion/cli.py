import argparse
import os
import sqlite3
from pathlib import Path

from .common import canonical, read_json
from .connectors import run_connector
from .ingest import MAX_BYTES, Ingestor


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["ingest", "connect", "records", "quarantine"])
    p.add_argument("--config")
    p.add_argument("--file")
    p.add_argument("--url")
    p.add_argument("--batch-size", type=int, default=100)
    p.add_argument("--max-batches", type=int)
    a = p.parse_args()
    try:
        store = Ingestor(os.environ.get("INGESTION_ROOT", ".local/ingestion"))
        if a.command == "connect":
            if not a.config:
                raise ValueError
            result = run_connector(store, read_json(a.config))
        elif a.command == "ingest":
            if bool(a.file) == bool(a.url):
                raise ValueError
            if a.url:
                data = store.fetch(a.url)
            else:
                with Path(a.file).open("rb") as handle:
                    data = handle.read(MAX_BYTES + 1)
            result = store.ingest(
                read_json(a.config), data, batch_size=a.batch_size, max_batches=a.max_batches
            )
        else:
            result = getattr(store, a.command)()
        print(canonical(result))
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error):
        p.exit(2, '{"error":"Invalid source or ingestion unavailable"}\n')


if __name__ == "__main__":
    main()
