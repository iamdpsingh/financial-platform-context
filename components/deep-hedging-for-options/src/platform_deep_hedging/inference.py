"""One-observation bounded hedge inference from a frozen data-only neural model."""

from datetime import UTC, datetime

import numpy as np

from .engine import load_artifact
from .market import digest, number, price_delta
from .network import Risk, policy


def stamp(value):
    if not isinstance(value, str) or len(value) > 64:
        raise ValueError("Aware timestamp required")
    result = datetime.fromisoformat(value)
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("Aware timestamp required")
    return result.astimezone(UTC)


def hedge(artifact, observation, max_age_seconds=5):
    config, weights = load_artifact(artifact)
    fields = {
        "spot",
        "remaining_years",
        "previous_position",
        "cash",
        "risk_stopped",
        "observed_at",
        "available_at",
        "decision_at",
    }
    if not isinstance(observation, dict) or set(observation) != fields:
        raise ValueError("Complete hedge observation required")
    age_limit = number(max_age_seconds, 0.001, 3600, "freshness limit")
    observed, available, decided = [
        stamp(observation[k]) for k in ["observed_at", "available_at", "decision_at"]
    ]
    if not observed <= available <= decided or (decided - observed).total_seconds() > age_limit:
        raise ValueError("Future-unavailable or stale observation")
    spot = number(observation["spot"], 0.0001, 1000000, "spot")
    tau = number(observation["remaining_years"], 0, config.maturity, "remaining years")
    previous = number(observation["previous_position"], -1000, 1000, "previous position")
    cash = number(observation["cash"], -1e12, 1e12, "cash")
    if type(observation["risk_stopped"]) is not bool:
        raise ValueError("Boolean stop state required")
    liability = float(price_delta(config, spot, tau)[0])
    stopped = observation["risk_stopped"] or cash + previous * spot - liability <= -config.stop_loss
    if tau == 0:
        target = 0.0
    else:
        proposal, _ = policy(config, weights, np.array([spot]), tau, np.array([previous]))
        projected, _ = Risk.project(config, proposal, np.array([spot]), np.array([stopped]))
        target = float(projected[0])
    return {
        "artifact_sha256": artifact["sha256"],
        "observation_sha256": digest(observation),
        "target_position": target,
        "trade_shares": target - previous,
        "risk_stopped": bool(stopped),
        "settlement_due": tau == 0,
        "liability_mark": liability,
        "route": "simulation",
        "live_routing_allowed": False,
        "requires_quality_and_external_risk_check": True,
    }
