import argparse

from .checks import reconcile, validate
from .common import canonical, read_json


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["validate", "reconcile"])
    p.add_argument("--records", required=True)
    p.add_argument("--rules", required=True)
    p.add_argument("--as-of")
    a = p.parse_args()
    try:
        records, rules = read_json(a.records), read_json(a.rules)
        result = (
            validate(records, rules, as_of=a.as_of)
            if a.command == "validate"
            else reconcile(records, **rules)
        )
        print(canonical(result))
        if not result["passed"]:
            raise SystemExit(1)
    except (ValueError, TypeError, KeyError, OSError):
        p.exit(2, '{"error":"Invalid quality input or rule configuration"}\n')
