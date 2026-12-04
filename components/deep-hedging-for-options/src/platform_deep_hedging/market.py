"""Declared option and bounded path contracts; no executable model serialization."""

import hashlib
import json
import math
from dataclasses import asdict, dataclass

import numpy as np


def integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Invalid {name}")
    return value


def number(value, low, high, name):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"Invalid {name}")
    return float(value)


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


@dataclass(frozen=True)
class Config:
    option: str = "call"
    spot: float = 100.0
    strike: float = 100.0
    maturity: float = 0.25
    rate: float = 0.02
    volatility: float = 0.2
    drift: float | None = None
    steps: int = 20
    cost_bps: float = 10.0
    borrowing_spread: float = 0.01
    max_position: float = 2.0
    max_notional: float = 250.0
    stop_loss: float = 10000.0
    premium: float | None = None
    hidden: int = 12

    def __post_init__(self):
        if self.option not in {"call", "put"}:
            raise ValueError("Only European calls/puts supported")
        for key, low, high in [
            ("spot", 0.01, 100000),
            ("strike", 0.01, 100000),
            ("maturity", 0.001, 2),
            ("rate", -0.1, 0.2),
            ("volatility", 0.01, 1),
            ("cost_bps", 0, 1000),
            ("borrowing_spread", 0, 0.2),
            ("max_position", 0.01, 10),
            ("max_notional", 0.01, 1000000),
            ("stop_loss", 0.001, 1000000),
        ]:
            number(getattr(self, key), low, high, key)
        integer(self.steps, 4, 64, "steps")
        integer(self.hidden, 4, 32, "hidden")
        if self.drift is not None:
            number(self.drift, -0.5, 0.5, "drift")
        if self.premium is not None:
            number(self.premium, 0, 1000000, "premium")


def config_from(value):
    if not isinstance(value, dict) or set(value) - set(Config.__dataclass_fields__):
        raise ValueError("Invalid configuration fields")
    return Config(**value)


def cdf(values):
    values = np.asarray(values, dtype=float)
    return np.fromiter(
        (0.5 * math.erfc(-float(v) / math.sqrt(2)) for v in values.flat), dtype=float
    ).reshape(values.shape)


def price_delta(config, spot, tau):
    values = np.asarray(spot, dtype=float)
    if not np.all(np.isfinite(values)) or np.any(values <= 0) or not math.isfinite(tau) or tau < 0:
        raise ValueError("Invalid valuation input")
    call = config.option == "call"
    if tau == 0:
        sign = 1 if call else -1
        payoff = np.maximum(sign * (values - config.strike), 0)
        delta = np.where(
            values == config.strike,
            0.5 if call else -0.5,
            (values > config.strike).astype(float)
            if call
            else -(values < config.strike).astype(float),
        )
        return payoff, delta
    d1 = (np.log(values / config.strike) + (config.rate + 0.5 * config.volatility**2) * tau) / (
        config.volatility * math.sqrt(tau)
    )
    d2 = d1 - config.volatility * math.sqrt(tau)
    discount = math.exp(-config.rate * tau)
    if call:
        return values * cdf(d1) - config.strike * discount * cdf(d2), cdf(d1)
    return config.strike * discount * cdf(-d2) - values * cdf(-d1), cdf(d1) - 1


def premium(config):
    return (
        float(price_delta(config, config.spot, config.maturity)[0])
        if config.premium is None
        else float(config.premium)
    )


def paths(config, seed, count):
    integer(seed, 0, 2**31 - 1, "seed")
    integer(count, 2, 2048, "path count")
    rng = np.random.default_rng(seed)
    dt = config.maturity / config.steps
    mu = config.rate if config.drift is None else config.drift
    increments = (mu - 0.5 * config.volatility**2) * dt + config.volatility * math.sqrt(
        dt
    ) * rng.standard_normal((count, config.steps))
    values = np.concatenate(
        [np.full((count, 1), config.spot), config.spot * np.exp(np.cumsum(increments, axis=1))],
        axis=1,
    )
    return check_paths(config, values)


def check_paths(config, values):
    result = np.asarray(values, dtype=float)
    if result.ndim != 2 or not 2 <= result.shape[0] <= 2048 or result.shape[1] != config.steps + 1:
        raise ValueError("Bounded path matrix with configured timeline required")
    if not np.all(np.isfinite(result)) or np.any(result < 0.0001) or np.any(result > 1000000):
        raise ValueError("Nonfinite or out-of-bounds prices")
    if not np.all(result[:, 0] == config.spot):
        raise ValueError("Path initial spot mismatch")
    return result


def config_dict(config):
    return asdict(config)
