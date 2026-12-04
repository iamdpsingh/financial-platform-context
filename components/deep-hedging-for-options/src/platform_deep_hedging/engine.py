"""Actual neural training, frozen evaluation and explicit candidate-quality gates."""

import copy
import math
import re

import numpy as np

from .market import config_dict, config_from, digest, integer, number, paths
from .network import initialize, rollout


def seed_list(values, maximum=32):
    if not isinstance(values, list) or not 2 <= len(values) <= maximum:
        raise ValueError("Bounded distinct seeds required")
    checked = [integer(v, 0, 2**31 - 1, "seed") for v in values]
    if len(set(checked)) != len(checked):
        raise ValueError("Duplicate seeds")
    return checked


def commitment(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("Frozen final-seed commitment required")
    return value


def expected_shortfall(losses, level=0.95):
    number(level, 0.000001, 0.999999, "tail level")
    values = sorted((float(v) for v in losses), reverse=True)
    if not values or any(not math.isfinite(v) for v in values):
        raise ValueError("Finite nonempty loss sample required")
    mass = (1 - level) * len(values)
    whole = int(math.floor(mass))
    fraction = mass - whole
    return (sum(values[:whole]) + (fraction * values[whole] if fraction else 0)) / mass


def summarize(result):
    pnl = result["pnl"]
    return {
        "paths": len(pnl),
        "pnl_mean": float(pnl.mean()),
        "pnl_stdev": float(pnl.std(ddof=1)),
        "mse": float(np.mean(pnl**2)),
        "rmse": float(np.sqrt(np.mean(pnl**2))),
        "loss_es95": expected_shortfall(-pnl),
        "mean_cost": float(result["costs"].mean()),
        "mean_funding": float(result["funding"].mean()),
        "mean_turnover": float(result["turnover"].mean()),
        "stopped_paths": int(result["risk_stopped"].sum()),
        "risk_violations": int(result["risk_violations"].sum()),
        "risk_limited_paths": int(result["risk_limited"].sum()),
        "terminal_inventory_max": float(np.max(np.abs(result["terminal_inventory"]))),
    }


def weights_to_json(weights):
    return [v.tolist() for v in weights]


def read_weights(config, value):
    if not isinstance(value, list) or len(value) != 6:
        raise ValueError("Six parameter arrays required")
    h = config.hidden
    shapes = [(4, h), (h,), (h, h), (h,), (h, 1), (1,)]
    result = []
    for array, shape in zip(value, shapes, strict=True):
        item = np.asarray(array, dtype=float)
        if item.shape != shape or not np.all(np.isfinite(item)) or np.any(np.abs(item) > 10000):
            raise ValueError("Invalid network parameters")
        # Reject boolean/string parameters rather than coercing them into model weights.
        leaves = np.asarray(array, dtype=object).flat
        if any(type(x) not in (int, float) for x in leaves):
            raise ValueError("Numeric weights required")
        result.append(item)
    return result


def validation_loss(config, weights, validation, count):
    return float(
        np.mean([rollout(config, paths(config, s, count), weights)["loss"] for s in validation])
    )


def train(
    config,
    epochs=200,
    batch_size=256,
    seed=1000,
    validation_seeds=None,
    learning_rate=0.003,
    final_seed_sha256=None,
    minimum_improvement_lower_bound=0.0,
    final_path_count=256,
):
    integer(final_path_count, 2, 1024, "final path count")
    integer(epochs, 2, 1000, "epochs")
    integer(batch_size, 8, 1024, "batch size")
    integer(seed, 0, 2**31 - epochs - 2, "seed")
    number(learning_rate, 0.00001, 0.1, "learning rate")
    number(minimum_improvement_lower_bound, -1000000, 1000000, "quality threshold")
    if epochs * batch_size * config.steps > 8000000:
        raise ValueError("Training work limit exceeded")
    validation = seed_list(
        [900000, 900001, 900002, 900003] if validation_seeds is None else validation_seeds, 8
    )
    training = list(range(seed + 1, seed + epochs + 1))
    if set(validation) & {seed, *training}:
        raise ValueError("Training/validation overlap")
    frozen = commitment(
        digest(list(range(3000000, 3000008))) if final_seed_sha256 is None else final_seed_sha256
    )
    weights = initialize(config, seed)
    initial_weights = weights_to_json(weights)
    first = validation_loss(config, weights, validation, batch_size)
    history = [{"epoch": 0, "validation_mse": first, "training_mse": None}]
    best, best_epoch, best_score = copy.deepcopy(weights), 0, first
    m, v = [np.zeros_like(w) for w in weights], [np.zeros_like(w) for w in weights]
    for epoch, path_seed in enumerate(training, 1):
        result = rollout(config, paths(config, path_seed, batch_size), weights, gradient=True)
        gradients = result["gradients"]
        norm = math.sqrt(sum(float(np.sum(g**2)) for g in gradients))
        scale = min(1, 100 / max(norm, 1e-20))
        for i, gradient in enumerate(gradients):
            g = gradient * scale
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g**2
            weights[i] -= (
                learning_rate
                * (m[i] / (1 - 0.9**epoch))
                / (np.sqrt(v[i] / (1 - 0.999**epoch)) + 1e-8)
            )
        if epoch % 10 == 0 or epoch == epochs:
            score = validation_loss(config, weights, validation, batch_size)
            history.append(
                {"epoch": epoch, "validation_mse": score, "training_mse": result["loss"]}
            )
            if score < best_score:
                best, best_epoch, best_score = copy.deepcopy(weights), epoch, score
    artifact = {
        "version": 1,
        "algorithm": "deep-hedging-mlp-v1",
        "objective": "mean_square_terminal_pnl",
        "config": config_dict(config),
        "weights": weights_to_json(best),
        "initial_weights_sha256": digest(initial_weights),
        "initialization_seed": seed,
        "training_seeds": training,
        "validation_seeds": validation,
        "training_parameters": {
            "epochs": epochs,
            "batch_size": batch_size,
            "learning_rate": learning_rate,
            "checkpoint_every": 10,
        },
        "training_transitions": epochs * batch_size * config.steps,
        "best_epoch": best_epoch,
        "history": history,
        "final_seed_sha256": frozen,
        "final_path_count": final_path_count,
        "minimum_improvement_lower_bound": minimum_improvement_lower_bound,
    }
    artifact["sha256"] = digest(artifact)
    return artifact


def load_artifact(value):
    fields = {
        "version",
        "algorithm",
        "objective",
        "config",
        "weights",
        "initial_weights_sha256",
        "initialization_seed",
        "training_seeds",
        "validation_seeds",
        "training_parameters",
        "training_transitions",
        "best_epoch",
        "history",
        "final_seed_sha256",
        "minimum_improvement_lower_bound",
        "final_path_count",
        "sha256",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or type(value["version"]) is not int
        or value["version"] != 1
    ):
        raise ValueError("Invalid artifact schema")
    if (
        value["algorithm"] != "deep-hedging-mlp-v1"
        or value["objective"] != "mean_square_terminal_pnl"
    ):
        raise ValueError("Unsupported model/objective")
    if digest({k: v for k, v in value.items() if k != "sha256"}) != value["sha256"]:
        raise ValueError("Artifact integrity mismatch")
    config = config_from(value["config"])
    weights = read_weights(config, value["weights"])
    args = value["training_parameters"]
    if not isinstance(args, dict) or set(args) != {
        "epochs",
        "batch_size",
        "learning_rate",
        "checkpoint_every",
    }:
        raise ValueError("Invalid training parameters")
    epochs = integer(args["epochs"], 2, 1000, "epochs")
    batch = integer(args["batch_size"], 8, 1024, "batch")
    number(args["learning_rate"], 0.00001, 0.1, "learning rate")
    if (
        args["checkpoint_every"] != 10
        or value["training_transitions"] != epochs * batch * config.steps
        or value["training_transitions"] > 8000000
    ):
        raise ValueError("Training work/provenance mismatch")
    seed = integer(value["initialization_seed"], 0, 2**31 - epochs - 2, "initialization seed")
    if value["training_seeds"] != list(range(seed + 1, seed + epochs + 1)):
        raise ValueError("Training seed provenance mismatch")
    validation = seed_list(value["validation_seeds"], 8)
    if set(validation) & {seed, *value["training_seeds"]}:
        raise ValueError("Split overlap")
    expected_initial = digest(weights_to_json(initialize(config, seed)))
    if value["initial_weights_sha256"] != expected_initial:
        raise ValueError("Initialization provenance mismatch")
    history = value["history"]
    expected_epochs = [0] + [i for i in range(1, epochs + 1) if i % 10 == 0 or i == epochs]
    if not isinstance(history, list) or [r["epoch"] for r in history] != expected_epochs:
        raise ValueError("Invalid checkpoint history")
    for index, row in enumerate(history):
        if set(row) != {"epoch", "validation_mse", "training_mse"}:
            raise ValueError("Invalid history fields")
        number(row["validation_mse"], 0, 1e20, "validation MSE")
        if index:
            number(row["training_mse"], 0, 1e20, "training MSE")
        elif row["training_mse"] is not None:
            raise ValueError("Invalid initial history")
    for row in history:
        integer(row["epoch"], 0, epochs, "checkpoint epoch")
    integer(value["best_epoch"], 0, epochs, "selected epoch")
    best = min(history, key=lambda row: row["validation_mse"])["epoch"]
    if value["best_epoch"] != best:
        raise ValueError("Wrong validation-selected checkpoint")
    commitment(value["final_seed_sha256"])
    integer(value["final_path_count"], 2, 1024, "final path count")
    number(value["minimum_improvement_lower_bound"], -1000000, 1000000, "quality threshold")
    return config, weights


def comparison(config, samples, weights, trace=False):
    learned = rollout(config, samples, weights, trace=trace)
    delta = rollout(config, samples)
    none = rollout(config, samples, baseline="none")
    results = {"learned": learned, "delta": delta, "unhedged": none}
    difference = delta["pnl"] ** 2 - learned["pnl"] ** 2
    output = {
        "policies": {name: summarize(value) for name, value in results.items()},
        "pnl_distributions": {name: value["pnl"].tolist() for name, value in results.items()},
        "paired_mse_improvement": float(difference.mean()),
        "paired_difference_stderr": float(difference.std(ddof=1) / math.sqrt(len(difference))),
    }
    if trace:
        output["trace"] = learned["trace"]
        output["settlement"] = learned["settlement"]
    return output


def scenario_config(config, scenario):
    if scenario is None:
        return config
    if not isinstance(scenario, dict) or set(scenario) - {
        "volatility",
        "drift",
        "cost_bps",
        "borrowing_spread",
    }:
        raise ValueError("Unsupported stress override")
    return config_from({**config_dict(config), **scenario})


def evaluate(artifact, evaluation_seeds, count=256, scenario=None, trace=False):
    config, weights = load_artifact(artifact)
    values = seed_list(evaluation_seeds)
    integer(count, 2, 1024, "evaluation path count")
    if len(values) * count * config.steps > 1000000 or type(trace) is not bool:
        raise ValueError("Evaluation work/options invalid")
    if set(values) & {
        artifact["initialization_seed"],
        *artifact["training_seeds"],
        *artifact["validation_seeds"],
    }:
        raise ValueError("Evaluation split reuse")
    config = scenario_config(config, scenario)
    reports = [
        comparison(config, paths(config, s, count), weights, trace and i == 0)
        for i, s in enumerate(values)
    ]
    per_seed = np.array([r["paired_mse_improvement"] for r in reports])
    mean = float(per_seed.mean())
    stderr = float(per_seed.std(ddof=1) / math.sqrt(len(per_seed)))
    return {
        "artifact_sha256": artifact["sha256"],
        "evaluation_seeds": values,
        "paths_per_seed": count,
        "scenario": scenario,
        "reports": reports,
        "mean_paired_mse_improvement": mean,
        "paired_seed_stderr": stderr,
        "approximate_normal_95_interval": [mean - 1.96 * stderr, mean + 1.96 * stderr],
        "training_disabled": True,
        "limits": "Declared GBM/synthetic scenario evaluation, with normal-approximation uncertainty; not empirical hedge superiority.",
    }


def assess(artifact, final_seeds, count=None):
    load_artifact(artifact)
    values = seed_list(final_seeds)
    if digest(values) != artifact["final_seed_sha256"]:
        raise ValueError("Final seed commitment mismatch")
    actual_count = (
        artifact["final_path_count"]
        if count is None
        else integer(count, 2, 1024, "final path count")
    )
    if actual_count != artifact["final_path_count"]:
        raise ValueError("Final path count differs from frozen protocol")
    report = evaluate(artifact, values, count=actual_count)
    lower = report["approximate_normal_95_interval"][0]
    no_violations = all(r["policies"]["learned"]["risk_violations"] == 0 for r in report["reports"])
    approved = (
        lower >= artifact["minimum_improvement_lower_bound"]
        and artifact["best_epoch"] > 0
        and no_violations
    )
    return {
        "evaluation": report,
        "quality_gate": {
            "approved": approved,
            "lower_bound": lower,
            "minimum_lower_bound": artifact["minimum_improvement_lower_bound"],
            "trained_checkpoint_selected": artifact["best_epoch"] > 0,
            "independent_risk_passed": no_violations,
            "scope": "declared synthetic research experiment",
            "live_routing_allowed": False,
        },
    }


def evaluate_paths(artifact, dataset, trace=False):
    config, weights = load_artifact(artifact)
    if (
        not isinstance(dataset, dict)
        or set(dataset) != {"source", "partition", "times", "path_ids", "paths"}
        or dataset["partition"] != "test"
    ):
        raise ValueError("Explicit external test-path dataset required")
    source = dataset["source"]
    if (
        not isinstance(source, dict)
        or set(source) != {"id", "kind", "rights"}
        or source["kind"] not in {"synthetic", "observed"}
    ):
        raise ValueError("Explicit source/rights required")
    for key in ["id", "rights"]:
        if not isinstance(source[key], str) or not 1 <= len(source[key].strip()) <= 512:
            raise ValueError("Invalid provenance assertion")
    expected = np.linspace(0, config.maturity, config.steps + 1)
    if not isinstance(dataset["times"], list) or any(
        type(v) not in (int, float) for v in dataset["times"]
    ):
        raise ValueError("Numeric rebalance times required")
    times = np.asarray(dataset["times"], dtype=float)
    if (
        times.shape != expected.shape
        or not np.all(np.isfinite(times))
        or not np.allclose(times, expected, rtol=0, atol=1e-12)
    ):
        raise ValueError("Configured causal rebalance timeline required")
    ids = dataset["path_ids"]
    if (
        not isinstance(ids, list)
        or len(ids) != len(dataset["paths"])
        or any(not isinstance(v, str) or not 1 <= len(v) <= 128 for v in ids)
        or len(set(ids)) != len(ids)
    ):
        raise ValueError("Distinct external path identities required")
    if type(trace) is not bool:
        raise ValueError("trace must be boolean")
    if any(type(v) not in (int, float) for row in dataset["paths"] for v in row):
        raise ValueError("Numeric external path values required")
    result = comparison(config, dataset["paths"], weights, trace)
    result.update(
        {
            "dataset_sha256": digest(dataset),
            "artifact_sha256": artifact["sha256"],
            "source": source,
            "training_disabled": True,
            "limits": "External authenticity/rights and absence from other private experiments are caller assertions; no true-market calibration is certified.",
        }
    )
    return result
