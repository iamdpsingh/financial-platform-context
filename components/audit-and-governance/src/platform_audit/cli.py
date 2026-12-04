"""Local JSON CLI; writes and private keys require trusted local filesystem access."""

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

from pydantic import ValidationError

from platform_audit.ledger import AuditError, Ledger
from platform_audit.models import canonical

MAX_INPUT = 4 * 1024 * 1024


def read_json(path):
    if path == "-":
        data = sys.stdin.buffer.read(MAX_INPUT + 1)
    else:
        with Path(path).open("rb") as handle:
            data = handle.read(MAX_INPUT + 1)
    if len(data) > MAX_INPUT:
        raise AuditError("Input exceeds 4 MiB limit")
    return json.loads(data)


def main():
    parser = argparse.ArgumentParser(description="Component 76 — local audit and governance")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    append = sub.add_parser("append")
    append.add_argument("--file", default="-", help="JSON event or event array, '-' for stdin")
    query = sub.add_parser("query")
    query.add_argument("--after", type=int, default=0)
    query.add_argument("--limit", type=int, default=100)
    query.add_argument("--component-id", type=int)
    query.add_argument("--kind", choices=["audit", "lineage", "decision", "research"])
    for field in ["actor", "resource", "correlation-id"]:
        query.add_argument("--" + field)
    verify = sub.add_parser("verify")
    verify.add_argument("--checkpoint", help="Previously saved trusted signed checkpoint JSON")
    sub.add_parser("checkpoint")
    lineage = sub.add_parser("lineage")
    lineage.add_argument("--entity", required=True)
    lineage.add_argument("--version", required=True)
    imported = sub.add_parser("import-iam")
    imported.add_argument("--file", default="-")
    imported.add_argument("--instance", required=True)
    args = parser.parse_args()
    database = Path(os.environ.get("AUDIT_DATABASE", ".local/audit.db"))
    key = Path(os.environ.get("AUDIT_KEY_FILE", ".local/audit.key"))
    try:
        ledger = (
            Ledger.initialize(database, key) if args.command == "init" else Ledger(database, key)
        )
        if args.command == "init":
            result = {"ledger_id": ledger.ledger_id, "initialized": True}
        elif args.command == "append":
            body = read_json(args.file)
            result = ledger.append(body if isinstance(body, list) else [body])
        elif args.command == "query":
            result = ledger.records(
                after=args.after,
                limit=args.limit,
                component_id=args.component_id,
                kind=args.kind,
                actor=args.actor,
                resource=args.resource,
                correlation_id=args.correlation_id,
            )
        elif args.command == "verify":
            result = ledger.verify(read_json(args.checkpoint) if args.checkpoint else None)
        elif args.command == "checkpoint":
            result = ledger.checkpoint()
        elif args.command == "lineage":
            result = ledger.lineage(args.entity, args.version)
        else:
            result = ledger.import_iam(read_json(args.file), args.instance)
        print(canonical(result))
    except AuditError as exc:
        parser.exit(2, canonical({"error": str(exc)}) + "\n")
    except (ValueError, TypeError, KeyError, sqlite3.Error, OSError, ValidationError):
        # Pydantic and JSON exceptions may contain the submitted sensitive data.
        parser.exit(2, canonical({"error": "Invalid input or unavailable storage"}) + "\n")
