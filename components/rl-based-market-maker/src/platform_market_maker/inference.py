"""Causal, fresh-snapshot quote proposals; never authorization to route an order."""

from .engine import ACTIONS, BUCKETS, Risk, digest, greedy, integer, load_artifact, number
from .replay import timestamp


def quote(artifact, observation, max_age_seconds=5):
    config, table = load_artifact(artifact)
    fields = {
        "bid",
        "ask",
        "previous_mid",
        "inventory",
        "cash_ticks",
        "step",
        "risk_stopped",
        "observed_at",
        "available_at",
        "decision_at",
    }
    if not isinstance(observation, dict) or set(observation) != fields:
        raise ValueError("Complete quote observation required")
    age_limit = number(max_age_seconds, 0.001, 3600, "freshness limit")
    observed, available, decided = [
        timestamp(observation[k]) for k in ["observed_at", "available_at", "decision_at"]
    ]
    if not observed <= available <= decided or (decided - observed).total_seconds() > age_limit:
        raise ValueError("Future-unavailable or stale observation")
    bid = integer(observation["bid"], 1, 100000000, "bid")
    ask = integer(observation["ask"], 1, 100000000, "ask")
    prior = integer(observation["previous_mid"], 1, 100000000, "previous midpoint")
    inventory = integer(
        observation["inventory"], -config.inventory_limit, config.inventory_limit, "inventory"
    )
    cash = integer(observation["cash_ticks"], -1000000000, 1000000000, "cash")
    step = integer(observation["step"], 0, config.horizon - 1, "elapsed step")
    if bid >= ask or type(observation["risk_stopped"]) is not bool:
        raise ValueError("Invalid book/stop state")
    mid = (bid + ask) // 2
    trend = (mid > prior) - (mid < prior)
    state = ((inventory + config.inventory_limit) * 3 + trend + 1) * BUCKETS + min(
        BUCKETS - 1, step * BUCKETS // config.horizon
    )
    action = greedy(table[state])
    stopped = (
        observation["risk_stopped"]
        or cash + inventory * mid - config.initial_cash <= -config.stop_loss_ticks
    )
    proposals = []
    for side, offset in zip(["buy", "sell"], ACTIONS[action], strict=True):
        if offset is None:
            continue
        price = mid + (-offset if side == "buy" else offset)
        post_only = price > 0 and (price < ask if side == "buy" else price > bid)
        if post_only and Risk.permit(config, inventory, cash, side, price, stopped):
            proposals.append(
                {"side": side, "price_ticks": price, "quantity": 1, "route": "simulation"}
            )
    return {
        "artifact_sha256": artifact["sha256"],
        "observation_sha256": digest(observation),
        "action": action,
        "quotes": proposals,
        "risk_stopped": stopped,
        "live_routing_allowed": False,
        "requires_quality_and_external_risk_check": True,
    }
