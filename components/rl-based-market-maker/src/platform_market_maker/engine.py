"""Seeded synthetic market making with actual tabular Q-learning, never live routing."""

import hashlib
import json
import math
import random
from dataclasses import asdict, dataclass
from statistics import mean, stdev

ACTIONS = ((1, 1), (2, 2), (1, 3), (3, 1), (None, 1), (1, None), (None, None))
BUCKETS = 5


def integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Invalid {label}")
    return value


def number(value, low, high, label):
    if type(value) not in (float, int) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"Invalid {label}")
    return float(value)


@dataclass(frozen=True)
class Config:
    horizon: int = 100
    inventory_limit: int = 4
    initial_mid: int = 1000
    initial_cash: int = 100000
    fee_ticks: int = 0
    liquidation_cost_ticks: int = 1
    max_notional: int = 10000
    stop_loss_ticks: int = 100
    inventory_penalty: float = 0.03
    liquidity: float = 0.7
    toxicity: float = 0.4
    drift: int = 0

    def __post_init__(self):
        for name, low, high in [
            ("horizon", 5, 500),
            ("inventory_limit", 1, 10),
            ("initial_mid", 100, 100000),
            ("initial_cash", 1, 100000000),
            ("fee_ticks", 0, 10),
            ("liquidation_cost_ticks", 0, 10),
            ("max_notional", 1, 10000000),
            ("stop_loss_ticks", 1, 1000000),
            ("drift", -1, 1),
        ]:
            integer(getattr(self, name), low, high, name)
        for name, low, high in [
            ("inventory_penalty", 0, 10),
            ("liquidity", 0, 1),
            ("toxicity", 0, 1),
        ]:
            number(getattr(self, name), low, high, name)

    @property
    def states(self):
        return (2 * self.inventory_limit + 1) * 3 * BUCKETS


def config_from(value):
    if not isinstance(value, dict) or set(value) - set(Config.__dataclass_fields__):
        raise ValueError("Invalid configuration fields")
    return Config(**value)


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


class Risk:
    """Deterministic pre-fill controls outside the learned policy."""

    @staticmethod
    def permit(config, inventory, cash, side, price, stopped):
        delta = 1 if side == "buy" else -1
        return (
            not stopped
            and abs(inventory + delta) <= config.inventory_limit
            and abs((inventory + delta) * price) <= config.max_notional
            and (side != "buy" or cash >= price + config.fee_ticks)
        )


class Market:
    def __init__(self, config, seed):
        self.config = config
        self.rng = random.Random(integer(seed, 0, 2**31 - 1, "seed"))  # noqa: S311 — simulation only
        self.mid = config.initial_mid
        self.previous_mid = self.mid
        self.cash = config.initial_cash
        self.inventory = self.time = self.fills = self.fees = self.penalty_sum = 0
        self.stopped = False
        self.last = None

    @property
    def state(self):
        trend = (self.mid > self.previous_mid) - (self.mid < self.previous_mid)
        time_bucket = min(BUCKETS - 1, self.time * BUCKETS // self.config.horizon)
        return (
            (self.inventory + self.config.inventory_limit) * 3 + trend + 1
        ) * BUCKETS + time_bucket

    @property
    def equity(self):
        return self.cash + self.inventory * self.mid

    def step(self, action):
        if self.time >= self.config.horizon:
            raise ValueError("Episode already finished")
        integer(action, 0, len(ACTIONS) - 1, "action")
        config = self.config
        before = self.equity
        old_mid = self.mid
        # Always draw all exogenous variables, even when orders are blocked/paused.
        shock = self.rng.choice((-2, -1, 0, 0, 1, 2)) + config.drift
        sell_arrival, buy_arrival = self.rng.random(), self.rng.random()
        trades = []
        for side, offset, arrival, adverse in [
            ("buy", ACTIONS[action][0], sell_arrival, max(-shock, 0)),
            ("sell", ACTIONS[action][1], buy_arrival, max(shock, 0)),
        ]:
            if offset is None:
                continue
            price = old_mid + (-offset if side == "buy" else offset)
            probability = min(
                1, config.liquidity * math.exp(-0.5 * offset) * (1 + config.toxicity * adverse)
            )
            if arrival < probability and Risk.permit(
                config, self.inventory, self.cash, side, price, self.stopped
            ):
                delta = 1 if side == "buy" else -1
                self.cash -= delta * price + config.fee_ticks
                self.inventory += delta
                self.fees += config.fee_ticks
                self.fills += 1
                trades.append({"side": side, "price_ticks": price, "quantity": 1})
        self.previous_mid, self.mid = old_mid, max(10, old_mid + shock)
        self.time += 1
        penalty = config.inventory_penalty * self.inventory**2
        self.penalty_sum += penalty
        terminal = self.time == config.horizon
        liquidation = 0
        if terminal:
            # Cash settlement of the remaining signed inventory at the final mark.
            liquidation = abs(self.inventory) * (config.liquidation_cost_ticks + config.fee_ticks)
            self.cash += self.inventory * self.mid - liquidation
            self.inventory = 0
            self.fees += liquidation
        self.stopped = self.stopped or self.equity - config.initial_cash <= -config.stop_loss_ticks
        reward = self.equity - before - penalty
        self.last = {
            "time": self.time,
            "mid_before": old_mid,
            "mid_after": self.mid,
            "action": action,
            "fills": trades,
            "cash_ticks": self.cash,
            "inventory": self.inventory,
            "equity_ticks": self.equity,
            "risk_stopped": self.stopped,
            "liquidation_cost_ticks": liquidation,
        }
        return self.state, reward, terminal

    def result(self):
        pnl = self.equity - self.config.initial_cash
        return {
            "pnl_ticks": pnl,
            "objective": pnl - self.penalty_sum,
            "fills": self.fills,
            "cost_ticks": self.fees,
            "inventory": self.inventory,
            "risk_stopped": self.stopped,
        }


def greedy(values):
    return max(range(len(ACTIONS)), key=lambda index: values[index])


def update(table, state, action, reward, next_state, terminal, alpha, gamma):
    target = reward if terminal else reward + gamma * max(table[next_state])
    table[state][action] += alpha * (target - table[state][action])


def episode(config, seed, table=None, baseline="inventory_skew", trace=False):
    market = Market(config, seed)
    events = []
    while market.time < config.horizon:
        if table is not None:
            action = greedy(table[market.state])
        elif baseline == "inventory_skew":
            action = 3 if market.inventory > 0 else 2 if market.inventory < 0 else 1
        elif baseline == "symmetric":
            action = 1
        else:
            raise ValueError("Unknown baseline")
        market.step(action)
        if trace:
            events.append(market.last)
    result = market.result()
    if trace:
        result["trace"] = events
    return result


def seeds(values, minimum=2):
    if not isinstance(values, list) or not minimum <= len(values) <= 100:
        raise ValueError("Unique bounded seeds required")
    checked = [integer(v, 0, 2**31 - 1, "seed") for v in values]
    if len(set(checked)) != len(checked):
        raise ValueError("Unique bounded seeds required")
    return checked


def comparison(config, values, table):
    policies = {
        "learned": [episode(config, seed, table) for seed in values],
        "inventory_skew": [episode(config, seed) for seed in values],
        "symmetric": [episode(config, seed, baseline="symmetric") for seed in values],
    }
    differences = [
        a["objective"] - b["objective"]
        for a, b in zip(policies["learned"], policies["inventory_skew"], strict=True)
    ]
    stderr = stdev(differences) / math.sqrt(len(differences))
    return {
        "episodes": policies,
        "mean_objective": {
            key: mean(r["objective"] for r in results) for key, results in policies.items()
        },
        "paired_difference_mean": mean(differences),
        "paired_difference_stderr": stderr,
        "approximate_normal_95_interval": [
            mean(differences) - 1.96 * stderr,
            mean(differences) + 1.96 * stderr,
        ],
        "limitations": "Synthetic paired seed scenarios; interval is descriptive normal approximation, not empirical trading skill or guaranteed superiority.",
    }


def train(config, episodes=400, seed=10, validation_seeds=None, alpha=0.15, gamma=0.97):
    integer(episodes, 2, 2000, "episodes")
    integer(seed, 0, 2**31 - 1 - episodes, "training seed")
    if episodes * config.horizon > 200000:
        raise ValueError("Training work limit exceeded")
    alpha = number(alpha, 0.001, 1, "alpha")
    gamma = number(gamma, 0, 1, "gamma")
    validation = seeds(
        [100000 + i for i in range(10)] if validation_seeds is None else validation_seeds
    )
    training = list(range(seed, seed + episodes))
    if set(training) & set(validation):
        raise ValueError("Training and validation seeds overlap")
    table = [[0.0] * len(ACTIONS) for _ in range(config.states)]
    visits = [[0] * len(ACTIONS) for _ in range(config.states)]
    rng = random.Random(seed)  # noqa: S311 — seeded training exploration, not security
    for i, episode_seed in enumerate(training):
        market = Market(config, episode_seed)
        epsilon = 0.3 - 0.25 * i / max(1, episodes - 1)
        while market.time < config.horizon:
            state = market.state
            action = rng.randrange(len(ACTIONS)) if rng.random() < epsilon else greedy(table[state])
            next_state, reward, terminal = market.step(action)
            update(table, state, action, reward, next_state, terminal, alpha, gamma)
            visits[state][action] += 1
    artifact = {
        "version": 1,
        "algorithm": "tabular-q",
        "config": asdict(config),
        "q": table,
        "training_seeds": training,
        "validation_seeds": validation,
        "alpha": alpha,
        "gamma": gamma,
        "training_steps": episodes * config.horizon,
        "visited_state_actions": sum(v > 0 for row in visits for v in row),
        "validation": comparison(config, validation, table),
    }
    artifact["sha256"] = digest(artifact)
    return artifact


def load_artifact(value):
    required = {
        "version",
        "algorithm",
        "config",
        "q",
        "training_seeds",
        "validation_seeds",
        "alpha",
        "gamma",
        "training_steps",
        "visited_state_actions",
        "validation",
        "sha256",
    }
    if (
        not isinstance(value, dict)
        or set(value) != required
        or type(value["version"]) is not int
        or value["version"] != 1
        or value["algorithm"] != "tabular-q"
    ):
        raise ValueError("Invalid artifact schema")
    unsigned = {k: v for k, v in value.items() if k != "sha256"}
    if digest(unsigned) != value["sha256"]:
        raise ValueError("Artifact integrity mismatch")
    config = config_from(value["config"])
    table = value["q"]
    if not isinstance(table, list) or len(table) != config.states:
        raise ValueError("Invalid Q dimensions")
    for row in table:
        if not isinstance(row, list) or len(row) != len(ACTIONS):
            raise ValueError("Invalid Q row")
        for item in row:
            number(item, -1e12, 1e12, "Q value")
    training = value["training_seeds"]
    if not isinstance(training, list) or not 2 <= len(training) <= 2000:
        raise ValueError("Invalid training provenance")
    for item in training:
        integer(item, 0, 2**31 - 1, "training seed")
    validation = seeds(value["validation_seeds"])
    if len(set(training)) != len(training) or set(training) & set(validation):
        raise ValueError("Invalid split provenance")
    number(value["alpha"], 0.001, 1, "alpha")
    number(value["gamma"], 0, 1, "gamma")
    integer(value["training_steps"], 1, 200000, "training steps")
    if value["training_steps"] != len(training) * config.horizon:
        raise ValueError("Training count mismatch")
    integer(
        value["visited_state_actions"], 1, config.states * len(ACTIONS), "visited state actions"
    )
    return config, table


def evaluate(artifact, evaluation_seeds, trace=False, scenario=None):
    config, table = load_artifact(artifact)
    values = seeds(evaluation_seeds)
    if set(values) & set(artifact["training_seeds"] + artifact["validation_seeds"]):
        raise ValueError("Evaluation seeds overlap training or validation")
    if type(trace) is not bool:
        raise ValueError("trace must be boolean")
    if scenario is not None:
        if not isinstance(scenario, dict) or set(scenario) - {"drift", "toxicity", "liquidity"}:
            raise ValueError("Only declared stress parameters may change")
        config = config_from({**asdict(config), **scenario})
    result = comparison(config, values, table)
    result.update(
        {
            "artifact_sha256": artifact["sha256"],
            "evaluation_seeds": values,
            "scenario": scenario,
            "config": asdict(config),
            "training_disabled": True,
        }
    )
    if trace:
        result["first_episode"] = episode(config, values[0], table, trace=True)
    return result
