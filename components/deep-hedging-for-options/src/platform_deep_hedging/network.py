"""Two-hidden-layer policy and analytical adjoints of self-financing hedging."""

import math

import numpy as np

from .market import check_paths, integer, premium, price_delta


def initialize(config, seed):
    rng = np.random.default_rng(integer(seed, 0, 2**31 - 1, "seed"))
    h = config.hidden
    return [
        rng.normal(0, 0.2, (4, h)),
        np.zeros(h),
        rng.normal(0, 0.2, (h, h)),
        np.zeros(h),
        rng.normal(0, 0.2, (h, 1)),
        np.zeros(1),
    ]


def policy(config, weights, spots, tau, previous):
    features = np.column_stack(
        [
            np.log(spots / config.strike),
            np.full(len(spots), tau / config.maturity),
            np.full(len(spots), config.volatility * math.sqrt(tau)),
            previous / config.max_position,
        ]
    )
    h1 = np.tanh(features @ weights[0] + weights[1])
    h2 = np.tanh(h1 @ weights[2] + weights[3])
    output = np.tanh(h2 @ weights[4] + weights[5])[:, 0]
    capacity = np.minimum(config.max_position, config.max_notional / spots)
    return capacity * output, (features, h1, h2, output, capacity)


def backward(weights, cache, adjoint, gradients):
    features, h1, h2, output, capacity = cache
    z3 = (adjoint * capacity * (1 - output**2))[:, None]
    gradients[4] += h2.T @ z3
    gradients[5] += z3.sum(axis=0)
    z2 = (z3 @ weights[4].T) * (1 - h2**2)
    gradients[2] += h1.T @ z2
    gradients[3] += z2.sum(axis=0)
    z1 = (z2 @ weights[2].T) * (1 - h1**2)
    gradients[0] += features.T @ z1
    gradients[1] += z1.sum(axis=0)
    return z1 @ weights[0].T


class Risk:
    """Projection outside policy selection; proposed models cannot bypass these limits."""

    @staticmethod
    def project(config, proposed, spots, stopped):
        if not np.all(np.isfinite(proposed)):
            raise ValueError("Nonfinite hedge proposal")
        capacity = np.minimum(config.max_position, config.max_notional / spots)
        target = np.where(stopped, 0, np.clip(proposed, -capacity, capacity))
        differentiable = (~stopped) & (np.abs(proposed) < capacity)
        return target, differentiable


def rollout(config, samples, weights=None, baseline="delta", gradient=False, trace=False):
    prices = check_paths(config, samples)
    if gradient and weights is None:
        raise ValueError("Gradient requires neural policy")
    if weights is None and baseline not in {"delta", "none"}:
        raise ValueError("Unknown baseline")
    count = len(prices)
    cash = np.full(count, premium(config))
    previous = np.zeros(count)
    stopped = np.zeros(count, dtype=bool)
    costs, funding, turnover = np.zeros(count), np.zeros(count), np.zeros(count)
    snapshots, caches = [], []
    violations = np.zeros(count, dtype=int)
    limited = np.zeros(count, dtype=bool)
    k = config.cost_bps / 10000
    dt = config.maturity / config.steps
    for index in range(config.steps):
        spots = prices[:, index]
        tau = config.maturity - index * dt
        liability = price_delta(config, spots, tau)[0]
        stopped |= cash + previous * spots - liability <= -config.stop_loss
        capacity = np.minimum(config.max_position, config.max_notional / spots)
        if weights is None:
            target = (
                np.clip(price_delta(config, spots, tau)[1], -capacity, capacity)
                if baseline == "delta"
                else np.zeros(count)
            )
            cache = None
        else:
            target, cache = policy(config, weights, spots, tau, previous)
        proposed = target.copy()
        target, policy_mask = Risk.project(config, proposed, spots, stopped)
        limited |= target != proposed
        violations += (
            (np.abs(target) > config.max_position + 1e-10)
            | (np.abs(target * spots) > config.max_notional + 1e-10)
        ).astype(int)
        delta = target - previous
        fee = k * spots * np.abs(delta)
        after_trade = cash - spots * delta - fee
        growth = np.exp((config.rate + np.where(after_trade < 0, config.borrowing_spread, 0)) * dt)
        next_cash = after_trade * growth
        costs += fee
        funding += next_cash - after_trade
        turnover += np.abs(delta)
        if gradient:
            caches.append((cache, policy_mask.copy(), spots, np.sign(delta), growth))
        if trace:
            snapshots.append(
                {
                    "step": index,
                    "spot": float(spots[0]),
                    "cash_before": float(cash[0]),
                    "previous_position": float(previous[0]),
                    "position": float(target[0]),
                    "trade": float(delta[0]),
                    "cost": float(fee[0]),
                    "funding": float(next_cash[0] - after_trade[0]),
                    "cash_after": float(next_cash[0]),
                    "risk_stopped": bool(stopped[0]),
                }
            )
        cash, previous = next_cash, target
    final_spot = prices[:, -1]
    liquidation = k * final_spot * np.abs(previous)
    payoff = price_delta(config, final_spot, 0)[0]
    terminal_cash = cash + previous * final_spot - liquidation
    pnl = terminal_cash - payoff
    costs += liquidation
    turnover += np.abs(previous)
    loss = float(np.mean(pnl**2))
    result = {
        "pnl": pnl,
        "costs": costs,
        "funding": funding,
        "turnover": turnover,
        "risk_stopped": stopped,
        "risk_violations": violations,
        "risk_limited": limited,
        "loss": loss,
        "terminal_inventory": np.zeros(count),
        "terminal_cash": terminal_cash,
        "liability": payoff,
    }
    if not math.isfinite(loss):
        raise ValueError("Nonfinite training/evaluation objective")
    if trace:
        result["trace"] = snapshots
        result["settlement"] = {
            "spot": float(final_spot[0]),
            "inventory_before": float(previous[0]),
            "cash_before": float(cash[0]),
            "liquidation_cost": float(liquidation[0]),
            "payoff": float(payoff[0]),
            "terminal_cash": float(terminal_cash[0]),
            "pnl": float(pnl[0]),
            "inventory_after": 0.0,
        }
    if gradient:
        gradients = [np.zeros_like(w) for w in weights]
        adj_cash = 2 * pnl / count
        adj_previous = adj_cash * (final_spot - k * final_spot * np.sign(previous))
        for cache, policy_mask, spots, sign, growth in reversed(caches):
            adj_after_trade = adj_cash * growth
            sensitivity = spots * (1 + k * sign)
            adj_target = adj_previous - adj_after_trade * sensitivity
            adj_inputs = backward(weights, cache, np.where(policy_mask, adj_target, 0), gradients)
            adj_previous = adj_after_trade * sensitivity + adj_inputs[:, 3] / config.max_position
            adj_cash = adj_after_trade
        result["gradients"] = gradients
    return result
