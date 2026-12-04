"""Recorded validation-only selection and commitment-bound candidate assessment."""

import re

from .engine import (
    config_from,
    digest,
    evaluate,
    integer,
    load_artifact,
    number,
    seeds,
    train,
)


def select(
    config,
    trials,
    validation_seeds,
    final_seed_sha256,
    min_lower_bound=0.0,
    max_stopped_fraction=0.1,
):
    validation = seeds(validation_seeds)
    if not isinstance(final_seed_sha256, str) or not re.fullmatch(
        r"[0-9a-f]{64}", final_seed_sha256
    ):
        raise ValueError("Final seed commitment required")
    if not isinstance(trials, list) or not 1 <= len(trials) <= 24:
        raise ValueError("One to 24 explicit trials required")
    threshold = number(min_lower_bound, -100000, 100000, "quality threshold")
    stop_limit = number(max_stopped_fraction, 0, 1, "stop limit")
    total = 0
    for trial in trials:
        if not isinstance(trial, dict) or set(trial) != {"episodes", "seed", "alpha", "gamma"}:
            raise ValueError("Explicit trial fields required")
        count = integer(trial["episodes"], 2, 2000, "episodes")
        integer(trial["seed"], 0, 2**31 - count - 1, "seed")
        number(trial["alpha"], 0.001, 1, "alpha")
        number(trial["gamma"], 0, 1, "gamma")
        if count * config.horizon > 200000 or set(
            range(trial["seed"], trial["seed"] + count)
        ) & set(validation):
            raise ValueError("Invalid trial split or budget")
        total += count * config.horizon
    if total > 4800000:
        raise ValueError("Selection budget exceeded")
    best, best_index, best_score = None, None, float("-inf")
    records = []
    for index, trial in enumerate(trials):
        artifact = train(config, validation_seeds=validation, **trial)
        score = artifact["validation"]["mean_objective"]["learned"]
        records.append(
            {
                "index": index,
                "parameters": trial,
                "validation": artifact["validation"]["mean_objective"],
                "artifact_sha256": artifact["sha256"],
            }
        )
        if score > best_score:
            best, best_index, best_score = artifact, index, score
    result = {
        "version": 1,
        "config": config.__dict__,
        "trials": records,
        "selected_index": best_index,
        "selected_artifact": best,
        "validation_seeds": validation,
        "final_seed_sha256": final_seed_sha256,
        "min_lower_bound": threshold,
        "max_stopped_fraction": stop_limit,
        "selection_metric": "validation_mean_objective",
    }
    result["sha256"] = digest(result)
    return result


def load_selection(value):
    required = {
        "version",
        "config",
        "trials",
        "selected_index",
        "selected_artifact",
        "validation_seeds",
        "final_seed_sha256",
        "min_lower_bound",
        "max_stopped_fraction",
        "selection_metric",
        "sha256",
    }
    if (
        not isinstance(value, dict)
        or set(value) != required
        or type(value["version"]) is not int
        or value["version"] != 1
    ):
        raise ValueError("Invalid selection schema")
    if digest({k: v for k, v in value.items() if k != "sha256"}) != value["sha256"]:
        raise ValueError("Selection integrity mismatch")
    config, _ = load_artifact(value["selected_artifact"])
    if (
        config != config_from(value["config"])
        or value["selection_metric"] != "validation_mean_objective"
    ):
        raise ValueError("Selection/model mismatch")
    validation = seeds(value["validation_seeds"])
    if validation != value["selected_artifact"]["validation_seeds"]:
        raise ValueError("Validation mismatch")
    records = value["trials"]
    if not isinstance(records, list) or not 1 <= len(records) <= 24:
        raise ValueError("Invalid trial records")
    best = integer(value["selected_index"], 0, len(records) - 1, "selected index")
    if records[best]["artifact_sha256"] != value["selected_artifact"]["sha256"]:
        raise ValueError("Selected artifact mismatch")
    for index, row in enumerate(records):
        if (
            set(row) != {"index", "parameters", "validation", "artifact_sha256"}
            or row["index"] != index
        ):
            raise ValueError("Invalid trial provenance")
        parameters = row["parameters"]
        if set(parameters) != {"episodes", "seed", "alpha", "gamma"}:
            raise ValueError("Invalid trial parameters")
        count = integer(parameters["episodes"], 2, 2000, "episodes")
        integer(parameters["seed"], 0, 2**31 - count - 1, "seed")
        number(parameters["alpha"], 0.001, 1, "alpha")
        number(parameters["gamma"], 0, 1, "gamma")
        if set(range(parameters["seed"], parameters["seed"] + count)) & set(validation):
            raise ValueError("Trial split overlap")
        for score in row["validation"].values():
            number(score, -1e12, 1e12, "validation score")
    expected = max(range(len(records)), key=lambda i: records[i]["validation"]["learned"])
    if best != expected:
        raise ValueError("Selection does not match declared metric")
    if records[best]["validation"] != value["selected_artifact"]["validation"]["mean_objective"]:
        raise ValueError("Selected validation result mismatch")
    selected = records[best]["parameters"]
    if value["selected_artifact"]["training_seeds"] != list(
        range(selected["seed"], selected["seed"] + selected["episodes"])
    ):
        raise ValueError("Selected training provenance mismatch")
    for field in ["alpha", "gamma"]:
        if value["selected_artifact"][field] != selected[field]:
            raise ValueError("Selected hyperparameter mismatch")
    if not isinstance(value["final_seed_sha256"], str) or not re.fullmatch(
        r"[0-9a-f]{64}", value["final_seed_sha256"]
    ):
        raise ValueError("Invalid final commitment")
    number(value["min_lower_bound"], -100000, 100000, "quality threshold")
    number(value["max_stopped_fraction"], 0, 1, "stop limit")
    return config


def assess(selection, final_seeds):
    load_selection(selection)
    values = seeds(final_seeds)
    if digest(values) != selection["final_seed_sha256"]:
        raise ValueError("Final seeds differ from frozen commitment")
    for row in selection["trials"]:
        trial = row["parameters"]
        if set(values) & set(range(trial["seed"], trial["seed"] + trial["episodes"])):
            raise ValueError("Final evaluation overlaps any search trial")
    result = evaluate(selection["selected_artifact"], values)
    stopped = sum(row["risk_stopped"] for row in result["episodes"]["learned"]) / len(values)
    lower = result["approximate_normal_95_interval"][0]
    passed = lower >= selection["min_lower_bound"] and stopped <= selection["max_stopped_fraction"]
    return {
        "selection_sha256": selection["sha256"],
        "evaluation": result,
        "quality_gate": {
            "approved": passed,
            "lower_bound": lower,
            "minimum_lower_bound": selection["min_lower_bound"],
            "stopped_fraction": stopped,
            "maximum_stopped_fraction": selection["max_stopped_fraction"],
            "scope": "declared synthetic experiment only",
            "live_routing_allowed": False,
        },
    }
