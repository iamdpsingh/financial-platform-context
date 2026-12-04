"""European Black–Scholes–Merton and explicit continuous-carry forwards."""

import math

from .common import num, obj, precision
from .models import (
    calibrate_sabr_slice,
    calibrate_svi_slice,
    fit_garch_volatility,
    heston_european_price,
)


def parameters(value):
    obj(value, ["spot", "strike", "years", "rate", "dividend_yield", "volatility", "kind"])
    s, k = [float(num(value[x], minimum=1e-12, maximum=1e12)) for x in ("spot", "strike")]
    t = float(num(value["years"], minimum=0, maximum=100))
    r, q = [float(num(value[x], minimum=-1, maximum=1)) for x in ("rate", "dividend_yield")]
    v = float(num(value["volatility"], minimum=0, maximum=5))
    kind = value["kind"]
    if kind not in {"call", "put"}:
        raise ValueError("European call or put required")
    return s, k, t, r, q, v, kind


def price(value):
    s, k, t, r, q, v, kind = parameters(value)
    sign = 1 if kind == "call" else -1
    discount_s = s * math.exp(-q * t)
    discount_k = k * math.exp(-r * t)
    if t == 0 or v == 0:
        return {
            "price": max(sign * (discount_s - discount_k), 0),
            "delta": None,
            "gamma": None,
            "vega": None,
            "theta": None,
            "rho": None,
            "boundary": "expiry" if t == 0 else "deterministic_zero_volatility",
        }
    root = math.sqrt(t)
    d1 = (math.log(s / k) + (r - q + v * v / 2) * t) / (v * root)
    d2 = d1 - v * root

    def cdf(x):
        return 0.5 * math.erfc(-x / math.sqrt(2))

    density = math.exp(-d1 * d1 / 2) / math.sqrt(2 * math.pi)
    result = sign * (discount_s * cdf(sign * d1) - discount_k * cdf(sign * d2))
    return {
        "price": max(result, 0),
        "delta": sign * math.exp(-q * t) * cdf(sign * d1),
        "gamma": math.exp(-q * t) * density / (s * v * root),
        "vega": discount_s * density * root,
        "theta": -discount_s * density * v / (2 * root)
        - sign * r * discount_k * cdf(sign * d2)
        + sign * q * discount_s * cdf(sign * d1),
        "rho": sign * k * t * math.exp(-r * t) * cdf(sign * d2),
        "boundary": None,
    }


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("action") in {
        "garch-volatility",
        "svi-calibrate",
        "sabr-calibrate",
        "heston-price",
    }:
        act = request["action"]
        if act == "garch-volatility":
            return fit_garch_volatility(
                request["returns"],
                vol=request.get("vol", "GARCH"),
                p=int(request.get("p", 1)),
                q=int(request.get("q", 1)),
                horizon=int(request.get("horizon", 5)),
                annualization=int(request.get("annualization", 252)),
            )
        if act == "svi-calibrate":
            return calibrate_svi_slice(request["log_moneyness"], request["total_variances"])
        if act == "sabr-calibrate":
            return calibrate_sabr_slice(
                float(request["forward"]),
                float(request["years"]),
                request["strikes"],
                request["market_vols"],
                beta=float(request.get("beta", 0.5)),
            )
        return heston_european_price(
            float(request["spot"]),
            float(request["strike"]),
            float(request["years"]),
            float(request["rate"]),
            float(request.get("dividend_yield", 0.0)),
            v0=float(request["v0"]),
            kappa=float(request["kappa"]),
            theta=float(request["theta"]),
            sigma=float(request["sigma"]),
            rho=float(request["rho"]),
            kind=request.get("kind", "call"),
        )

    obj(request, ["action"], ["option", "market_price", "spot", "rate", "carry", "years"])
    if request["action"] == "forward":
        s = float(num(request["spot"], minimum=0, maximum=1e12))
        r = float(num(request["rate"], minimum=-1, maximum=1))
        carry = float(num(request["carry"], minimum=-1, maximum=1))
        t = float(num(request["years"], minimum=0, maximum=100))
        return {
            "forward_price": s * math.exp((r + carry) * t),
            "convention": "continuous net carry, no discrete dividends/funding frictions",
        }
    value = request["option"]
    result = price(value)
    if request["action"] == "price":
        return result
    if request["action"] != "implied-volatility":
        raise ValueError("Unknown action")
    s, k, t, r, q, v, kind = parameters(value)
    if t <= 0:
        raise ValueError("Expiry volatility unidentified")
    target = float(num(request["market_price"], minimum=0, maximum=1e12))
    low, high = 0.0, 5.0
    minimum = price({**value, "volatility": "0"})["price"]
    maximum = price({**value, "volatility": "5"})["price"]
    if target < minimum - 1e-10 or target > maximum + 1e-10:
        raise ValueError("Price outside bounded no-arbitrage/volatility domain")
    if abs(target - minimum) < 1e-10:
        return {"implied_volatility": 0.0, "iterations": 0}
    for _ in range(100):
        mid = (low + high) / 2
        model = price({**value, "volatility": str(mid)})["price"]
        if model > target:
            high = mid
        else:
            low = mid
    implied = (low + high) / 2
    if abs(price({**value, "volatility": str(implied)})["price"] - target) > 1e-7 * max(1, target):
        raise ValueError("Volatility solver did not converge")
    return {"implied_volatility": implied, "iterations": 100}
