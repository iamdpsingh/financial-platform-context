"""Bounded data-only JSON CLI; errors never echo supplied model contents."""

import argparse
import json
import sys
from pathlib import Path

from .engine import config_from, evaluate, train
from .inference import quote
from .ppo import train_ppo_market_maker
from .protocol import assess, select
from .replay import replay


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def invalid_constant(_value):
    raise ValueError("Non-finite JSON value")


def run(body):
    if not isinstance(body, dict):
        raise ValueError("Object required")
    action = body.get("action")
    if action == "train":
        if set(body) - {
            "action",
            "config",
            "episodes",
            "seed",
            "validation_seeds",
            "alpha",
            "gamma",
        }:
            raise ValueError("Unknown training field")
        config = config_from(body.get("config", {}))
        options = {k: v for k, v in body.items() if k not in {"action", "config"}}
        return train(config, **options)
    if action == "evaluate":
        if set(body) - {"action", "artifact", "evaluation_seeds", "trace", "scenario"}:
            raise ValueError("Unknown evaluation field")
        return evaluate(
            body["artifact"],
            body["evaluation_seeds"],
            body.get("trace", False),
            body.get("scenario"),
        )
    if action == "select":
        if set(body) - {
            "action",
            "config",
            "trials",
            "validation_seeds",
            "final_seed_sha256",
            "min_lower_bound",
            "max_stopped_fraction",
        }:
            raise ValueError("Unknown selection field")
        options = {k: v for k, v in body.items() if k not in {"action", "config"}}
        return select(config_from(body.get("config", {})), **options)
    if action == "assess":
        if set(body) != {"action", "selection", "final_seeds"}:
            raise ValueError("Invalid assessment fields")
        return assess(body["selection"], body["final_seeds"])
    if action == "replay":
        if set(body) - {
            "action",
            "artifact",
            "dataset",
            "partition",
            "latency_events",
            "queue_ahead",
            "quote_lifetime_events",
            "trace",
        }:
            raise ValueError("Unknown replay field")
        return replay(**{k: v for k, v in body.items() if k != "action"})
    if action == "quote":
        if set(body) - {"action", "artifact", "observation", "max_age_seconds"}:
            raise ValueError("Unknown inference field")
        return quote(**{k: v for k, v in body.items() if k != "action"})
    if action == "ppo_train":
        config = config_from(body.get("config", {}))
        return train_ppo_market_maker(
            config, **{k: v for k, v in body.items() if k not in {"action", "config"}}
        )
    raise ValueError("Unsupported action")


def main():
    parser = argparse.ArgumentParser(
        description="Component 79: synthetic RL market-making research"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("run")
    command.add_argument("--file", type=Path, required=True)
    args = parser.parse_args()
    try:
        with args.file.open("rb") as stream:
            raw = stream.read(1048577)
        if len(raw) > 1048576:
            raise ValueError("Input too large")
        body = json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid_constant)
        response = {"component_id": 79, "status": "ok", "result": run(body)}
        print(json.dumps(response, allow_nan=False, separators=(",", ":")))
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, OverflowError, RecursionError):
        print(
            json.dumps(
                {"component_id": 79, "status": "error", "error": "Invalid or unsupported request"}
            )
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
