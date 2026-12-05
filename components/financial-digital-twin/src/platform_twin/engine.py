"""Seeded value/noise participants and conserved batch-cleared limit markets."""

import random
import statistics
from decimal import ROUND_FLOOR, Decimal

from .common import digest, integer, num, obj, precision, rows, text
from .multi_agent import simulate_heterogeneous_market


@precision
def analyze(r):
    if isinstance(r, dict) and r.get("mode") == "heterogeneous":
        return simulate_heterogeneous_market(
            seed=int(r.get("seed", 42)),
            steps=int(r.get("steps", 200)),
            initial_price=float(r.get("initial_price", 100.0)),
            n_value=int(r.get("n_value", 5)),
            n_momentum=int(r.get("n_momentum", 5)),
            n_noise=int(r.get("n_noise", 5)),
            impact_lambda=float(r.get("impact_lambda", 0.002)),
            fundamental_vol=float(r.get("fundamental_vol", 0.005)),
            noise_sigma=float(r.get("noise_sigma", 0.4)),
        )

    obj(
        r,
        [
            "seed",
            "steps",
            "fundamental_ticks",
            "noise_ticks",
            "max_order_units",
            "fee_bps",
            "participants",
            "reference_moments",
        ],
    )
    rng = random.Random(integer(r["seed"], 0, 2**32 - 1))  # noqa: S311 — reproducible synthetic simulation, not security randomness
    steps = integer(r["steps"], 1, 500)
    noise = integer(r["noise_ticks"], 0, 10000)
    maximum = integer(r["max_order_units"], 1, 10000)
    fee_rate = num(r["fee_bps"], 0, 1000) / 10000
    fundamental = [integer(v, 1, 10**9) for v in rows(r["fundamental_ticks"], 500)]
    if len(fundamental) != steps:
        raise ValueError("Aligned fundamental scenario required")
    accounts = {}
    for p in rows(r["participants"], 40):
        obj(p, ["id", "style", "cash", "inventory", "bias_ticks"])
        identity = text(p["id"])
        if identity in accounts or p["style"] not in {"value", "noise"}:
            raise ValueError("Unique supported participants required")
        accounts[identity] = {
            "style": p["style"],
            "cash": num(p["cash"], 0),
            "inventory": integer(p["inventory"], 0, 1000000),
            "bias": integer(p["bias_ticks"], -10000, 10000),
        }
    if len(accounts) < 2 or steps * len(accounts) > 20000:
        raise ValueError("Bounded interacting participants required")
    initial_cash = sum((p["cash"] for p in accounts.values()), Decimal(0))
    initial_inventory = sum(p["inventory"] for p in accounts.values())
    fee_pool = Decimal(0)
    last = fundamental[0]
    trades = []
    marks = []
    sequence = 0
    for step in range(steps):
        buy = []
        sell = []
        names = sorted(accounts)
        rng.shuffle(names)
        for identity in names:
            p = accounts[identity]
            side = (
                ("buy" if last < fundamental[step] + p["bias"] else "sell")
                if p["style"] == "value"
                else rng.choice(["buy", "sell"])
            )
            price = max(
                1,
                min(
                    10**9,
                    fundamental[step] + p["bias"]
                    if p["style"] == "value"
                    else last + rng.randint(-noise, noise),
                ),
            )
            capacity = (
                int(
                    (p["cash"] / (Decimal(price) * (1 + fee_rate))).to_integral_value(
                        rounding=ROUND_FLOOR
                    )
                )
                if side == "buy"
                else p["inventory"]
            )
            quantity = min(maximum, capacity)
            if quantity <= 0:
                continue
            sequence += 1
            order = {"owner": identity, "price": price, "quantity": quantity, "sequence": sequence}
            (buy if side == "buy" else sell).append(order)
        buy.sort(key=lambda o: (-o["price"], o["sequence"]))
        sell.sort(key=lambda o: (o["price"], o["sequence"]))
        while buy and sell and buy[0]["price"] >= sell[0]["price"]:
            b, s = buy[0], sell[0]
            qty = min(b["quantity"], s["quantity"])
            price = b["price"] if b["sequence"] < s["sequence"] else s["price"]
            gross = Decimal(price) * qty
            fee = gross * fee_rate
            accounts[b["owner"]]["cash"] -= gross + fee
            accounts[s["owner"]]["cash"] += gross - fee
            accounts[b["owner"]]["inventory"] += qty
            accounts[s["owner"]]["inventory"] -= qty
            fee_pool += 2 * fee
            last = price
            trades.append(
                {
                    "step": step,
                    "buyer": b["owner"],
                    "seller": s["owner"],
                    "price_ticks": price,
                    "quantity": qty,
                    "fee_each": str(fee),
                }
            )
            b["quantity"] -= qty
            s["quantity"] -= qty
            if b["quantity"] == 0:
                buy.pop(0)
            if s["quantity"] == 0:
                sell.pop(0)
        marks.append(last)
    returns = [b / a - 1 for a, b in zip(marks[:-1], marks[1:], strict=True)]
    mean = statistics.mean(returns) if returns else 0.0
    stdev = statistics.stdev(returns) if len(returns) > 1 else 0.0
    reference = r["reference_moments"]
    comparison = None
    if reference is not None:
        obj(reference, ["mean_return", "return_stdev", "tolerance", "source"])
        text(reference["source"], 2000)
        target_mean = float(num(reference["mean_return"]))
        target_stdev = float(num(reference["return_stdev"], 0))
        tolerance = float(num(reference["tolerance"], 0))
        comparison = {
            "within_supplied_tolerance": abs(mean - target_mean) <= tolerance
            and abs(stdev - target_stdev) <= tolerance,
            "source": reference["source"],
            "interpretation": "Descriptive supplied-reference moment comparison, not empirical calibration or market realism validation",
        }
    cash_residual = (
        initial_cash - sum((p["cash"] for p in accounts.values()), Decimal(0)) - fee_pool
    )
    inventory_residual = initial_inventory - sum(p["inventory"] for p in accounts.values())
    if (
        any(p["cash"] < 0 or p["inventory"] < 0 for p in accounts.values())
        or cash_residual != 0
        or inventory_residual != 0
    ):
        raise ValueError("Simulation conservation invariant failed")
    return {
        "model": "seeded-value-noise-limit-market-v1",
        "assumptions_sha256": digest(r),
        "participants": {
            identity: {"cash": str(p["cash"]), "inventory": p["inventory"]}
            for identity, p in sorted(accounts.items())
        },
        "trades": trades,
        "mark_ticks": marks,
        "fees": str(fee_pool),
        "cash_residual": str(cash_residual),
        "inventory_residual": inventory_residual,
        "moments": {
            "mean_return": mean,
            "return_stdev": stdev,
            "trade_count": len(trades),
            "volume": sum(t["quantity"] for t in trades),
        },
        "reference_comparison": comparison,
        "interpretation": "Synthetic conditional market; no claim of empirically calibrated stylized facts. Seed reproducibility is within the recorded Python runtime.",
    }
