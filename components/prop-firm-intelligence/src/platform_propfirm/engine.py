"""Operator-supplied versioned challenge rules and timezone-aware sampled drawdown checks."""

from datetime import datetime
from zoneinfo import ZoneInfo

from .common import integer, num, obj, precision, rows, stamp, text


@precision
def analyze(request):
    obj(request, ["rules", "samples"])
    r = request["rules"]
    obj(
        r,
        [
            "version",
            "effective_at",
            "timezone",
            "initial_balance",
            "daily_loss_fraction",
            "total_loss_fraction",
            "total_basis",
            "daily_basis",
            "profit_target_fraction",
            "minimum_days",
            "fee",
            "citation",
        ],
    )
    text(r["version"])
    text(r["citation"], 2048)
    effective = stamp(r["effective_at"])
    zone = ZoneInfo(r["timezone"])
    initial = num(r["initial_balance"], minimum=0)
    daily = num(r["daily_loss_fraction"], minimum=0, maximum=1)
    total = num(r["total_loss_fraction"], minimum=0, maximum=1)
    target = num(r["profit_target_fraction"], minimum=0, maximum=10)
    fee = num(r["fee"], minimum=0)
    days_required = integer(r["minimum_days"], 0, 365)
    if (
        initial <= 0
        or r["total_basis"] not in {"static_initial", "trailing_balance", "trailing_equity"}
        or r["daily_basis"] not in {"balance_at_reset", "equity_at_reset"}
    ):
        raise ValueError("Explicit positive balance and supported rule bases required")
    previous = None
    session = None
    day_base = None
    peak = initial
    breached = False
    history = []
    trading_days = set()
    last_balance = initial
    for sample in rows(request["samples"], maximum=10000):
        obj(sample, ["timestamp", "balance", "open_pnl", "costs", "traded"])
        time = stamp(sample["timestamp"])
        balance = num(sample["balance"])
        pnl = num(sample["open_pnl"])
        costs = num(sample["costs"], minimum=0)
        if (
            time < effective
            or previous is not None
            and time <= previous
            or type(sample["traded"]) is not bool
        ):
            raise ValueError("Ordered effective explicit challenge samples required")
        local = datetime.fromisoformat(time.replace("Z", "+00:00")).astimezone(zone)
        date = local.date().isoformat()
        equity = balance + pnl - costs
        if date != session:
            if local.hour != 0 or local.minute != 0 or local.second != 0:
                raise ValueError("Explicit midnight reset sample required for each day")
            session = date
            day_base = balance if r["daily_basis"] == "balance_at_reset" else equity
        if sample["traded"]:
            trading_days.add(date)
        metric = (
            balance
            if r["total_basis"] == "trailing_balance"
            else equity
            if r["total_basis"] == "trailing_equity"
            else initial
        )
        peak = max(peak, metric)
        daily_floor = day_base - initial * daily
        total_floor = (initial if r["total_basis"] == "static_initial" else peak) - initial * total
        reasons = []
        if equity < daily_floor:
            reasons.append("daily_loss")
        if equity < total_floor:
            reasons.append("total_loss")
        breached = breached or bool(reasons)
        history.append(
            {
                "timestamp": time,
                "local_day": date,
                "equity": str(equity),
                "daily_floor": str(daily_floor),
                "total_floor": str(total_floor),
                "breaches": reasons,
                "breach_latched": breached,
            }
        )
        previous = time
        last_balance = balance
    achieved = (
        not breached
        and last_balance >= initial * (1 + target)
        and len(trading_days) >= days_required
    )
    return {
        "rule_version": r["version"],
        "rule_citation": r["citation"],
        "history": history,
        "breached": breached,
        "trading_days": len(trading_days),
        "profit_target_achieved": achieved,
        "net_balance_change_after_fee": str(last_balance - initial - fee),
        "limitations": "sampled equity checks only, explicit midnight local reset samples, no interpolation over unobserved breaches, hypothetical supplied rule version not current firm terms or pass probability",
    }
