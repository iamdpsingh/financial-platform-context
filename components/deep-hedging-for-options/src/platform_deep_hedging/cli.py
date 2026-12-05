"""Bounded data-only JSON interfaces for trainable option hedging."""

import argparse
import json
import sys
from pathlib import Path

from .engine import assess, evaluate, evaluate_paths, train
from .inference import hedge
from .market import config_from
from .torch_hedge import train_torch_deep_hedger


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def invalid_constant(_value):
    raise ValueError("Nonfinite JSON value")


def run(body):
    if not isinstance(body, dict):
        raise ValueError("Object required")
    action = body.get("action")
    if action == "train":
        allowed = {
            "action",
            "config",
            "epochs",
            "batch_size",
            "seed",
            "validation_seeds",
            "learning_rate",
            "final_seed_sha256",
            "minimum_improvement_lower_bound",
            "final_path_count",
        }
        if set(body) - allowed:
            raise ValueError("Unknown training field")
        return train(
            config_from(body.get("config", {})),
            **{k: v for k, v in body.items() if k not in {"action", "config"}},
        )
    if action == "evaluate":
        if set(body) - {"action", "artifact", "evaluation_seeds", "count", "scenario", "trace"}:
            raise ValueError("Unknown evaluation field")
        return evaluate(**{k: v for k, v in body.items() if k != "action"})
    if action == "assess":
        if set(body) - {"action", "artifact", "final_seeds", "count"}:
            raise ValueError("Unknown assessment field")
        return assess(**{k: v for k, v in body.items() if k != "action"})
    if action == "evaluate_paths":
        if set(body) - {"action", "artifact", "dataset", "trace"}:
            raise ValueError("Unknown path evaluation field")
        return evaluate_paths(**{k: v for k, v in body.items() if k != "action"})
    if action == "hedge":
        if set(body) - {"action", "artifact", "observation", "max_age_seconds"}:
            raise ValueError("Unknown inference field")
        return hedge(**{k: v for k, v in body.items() if k != "action"})
    if action == "torch_hedge":
        config = config_from(body.get("config", {}))
        return train_torch_deep_hedger(
            config, **{k: v for k, v in body.items() if k not in {"action", "config"}}
        )
    raise ValueError("Unsupported action")


def main():
    parser = argparse.ArgumentParser(description="Component 80: neural option hedging research")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("run")
    command.add_argument("--file", type=Path, required=True)
    args = parser.parse_args()
    try:
        with args.file.open("rb") as stream:
            raw = stream.read(2097153)
        if len(raw) > 2097152:
            raise ValueError("Input too large")
        body = json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid_constant)
        print(
            json.dumps(
                {"component_id": 80, "status": "ok", "result": run(body)},
                allow_nan=False,
                separators=(",", ":"),
            )
        )
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, OverflowError, RecursionError):
        print(
            json.dumps(
                {"component_id": 80, "status": "error", "error": "Invalid or unsupported request"}
            )
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
