"""Single-instrument, supplied-signal next-open simulation with exact cash accounting."""

from decimal import ROUND_FLOOR

from .common import integer, num, obj, precision, rows, stamp, text
from .vectorized import run_vectorized_backtest


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("mode") == "vectorized":
        return run_vectorized_backtest(
            request["prices"],
            request["target_weights"],
            cost_bps=float(request.get("cost_bps", 2.0)),
            borrow_bps_pa=float(request.get("borrow_bps_pa", 50.0)),
            initial_nav=float(request.get("initial_nav", 100_000.0)),
            periods_per_year=int(request.get("periods_per_year", 252)),
        )

    obj(
        request,
        [
            "currency",
            "initial_cash",
            "bars",
            "signals",
            "fee_per_share",
            "slippage_bps",
            "max_participation",
        ],
    )
    text(request["currency"], 3)
    cash = num(request["initial_cash"], minimum=0)
    fee = num(request["fee_per_share"], minimum=0)
    slippage = num(request["slippage_bps"], minimum=0, maximum=10000)
    participation = num(request["max_participation"], minimum=0, maximum=1)
    quantity = num("0")
    trades = []
    curve = []
    signal_rows = []
    last = ""
    inactive = False
    if cash <= 0 or participation <= 0:
        raise ValueError("Positive initial cash/participation required")
    for s in rows(request["signals"], maximum=1000, empty=True):
        obj(s, ["id", "decided_at", "available_at", "target_quantity"])
        text(s["id"])
        decided = stamp(s["decided_at"])
        available = stamp(s["available_at"])
        integer(s["target_quantity"], 0, 10**9)
        if available < decided:
            raise ValueError("Signal unavailable at decision")
        signal_rows.append({**s, "available_at": available})
    if len({s["id"] for s in signal_rows}) != len(signal_rows) or len(
        {s["available_at"] for s in signal_rows}
    ) != len(signal_rows):
        raise ValueError("Unique signals with unambiguous availability required")
    signal_rows.sort(key=lambda s: s["available_at"])
    cursor = 0
    target = 0
    for b in rows(request["bars"], maximum=10000):
        obj(
            b,
            [
                "open_at",
                "close_at",
                "available_at",
                "open",
                "close",
                "volume",
                "split_factor",
                "dividend_per_share",
                "tradable",
                "terminal_cash_per_share",
                "citation",
            ],
        )
        opened = stamp(b["open_at"])
        closed = stamp(b["close_at"])
        available = stamp(b["available_at"])
        op = num(b["open"], minimum=0)
        close = num(b["close"], minimum=0)
        volume = num(b["volume"], minimum=0)
        split = num(b["split_factor"], minimum=0)
        dividend = num(b["dividend_per_share"], minimum=0)
        text(b["citation"], 2048)
        if (
            opened <= last
            or closed <= opened
            or available < closed
            or min(op, close, split) <= 0
            or type(b["tradable"]) is not bool
            or inactive
        ):
            raise ValueError("Ordered unambiguous sessions and valid bars required")
        last = closed
        quantity *= split
        cash += quantity * dividend
        while cursor < len(signal_rows) and signal_rows[cursor]["available_at"] < opened:
            target = signal_rows[cursor]["target_quantity"]
            cursor += 1
        if not b["tradable"]:
            recovery = num(b["terminal_cash_per_share"], minimum=0)
            cash += quantity * recovery
            trades.append(
                {
                    "open_at": opened,
                    "side": "terminal",
                    "quantity": str(quantity),
                    "price": str(recovery),
                    "fee": "0",
                }
            )
            quantity = num("0")
            inactive = True
        else:
            if b["terminal_cash_per_share"] is not None:
                raise ValueError("Unexpected terminal settlement on tradable bar")
            desired = num(target) - quantity
            sign = 1 if desired >= 0 else -1
            price = op * (1 + sign * slippage / 10000)
            if price <= 0:
                raise ValueError("Invalid simulated execution price")
            capacity = (volume * participation).to_integral_value(rounding=ROUND_FLOOR)
            amount = min(abs(desired), capacity)
            if sign > 0:
                amount = min(amount, (cash / (price + fee)).to_integral_value(rounding=ROUND_FLOOR))
            else:
                amount = min(amount, quantity)
            if amount > 0:
                commission = amount * fee
                cash -= sign * amount * price + commission
                quantity += sign * amount
                trades.append(
                    {
                        "open_at": opened,
                        "side": "buy" if sign > 0 else "sell",
                        "quantity": str(amount),
                        "price": str(price),
                        "fee": str(commission),
                        "bar_citation": b["citation"],
                    }
                )
        equity = cash + quantity * close
        curve.append(
            {
                "close_at": closed,
                "cash": str(cash),
                "quantity": str(quantity),
                "equity": str(equity),
            }
        )
    return {
        "currency": request["currency"],
        "trades": trades,
        "equity_curve": curve,
        "final_equity": curve[-1]["equity"],
        "total_return": str(num(curve[-1]["equity"]) / num(request["initial_cash"]) - 1),
        "assumptions": "single supplied universe/instrument, long-only integer target shares, strict pre-open signal availability, explicit split/dividend/terminal recovery, simulated next-open execution; no empirical strategy validity",
    }
