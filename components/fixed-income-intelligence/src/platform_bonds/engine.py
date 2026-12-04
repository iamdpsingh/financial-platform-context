"""Plain fixed-rate bullet bonds with explicit regular coupon schedules."""

import math

from .common import day, integer, num, obj, precision, rows, text
from .curves import bootstrap_zero_curve, fit_nelson_siegel_svensson, key_rate_durations


def schedule(request):
    obj(
        request,
        [
            "settlement",
            "previous_coupon",
            "coupon_dates",
            "frequency",
            "face",
            "coupon_rate",
            "currency",
            "day_count",
        ],
        ["yield", "clean_price", "curve"],
    )
    settle = day(request["settlement"])
    previous = day(request["previous_coupon"])
    dates = [day(d) for d in rows(request["coupon_dates"], maximum=200)]
    frequency = integer(request["frequency"], 1, 12)
    if (
        frequency not in {1, 2, 4, 12}
        or dates != sorted(set(dates))
        or not previous <= settle < dates[0]
    ):
        raise ValueError("Ordered future coupons and settlement within first period required")
    # Validate regular month/day schedules, including consistent month-end dates.
    import calendar

    all_dates = [previous, *dates]
    months = 12 // frequency
    for a, b in zip(all_dates, all_dates[1:], strict=False):
        if (b.year - a.year) * 12 + b.month - a.month != months:
            raise ValueError("Irregular coupon schedule outside scope")
        end_a = a.day == calendar.monthrange(a.year, a.month)[1]
        end_b = b.day == calendar.monthrange(b.year, b.month)[1]
        if not (a.day == b.day or end_a and end_b):
            raise ValueError("Irregular day schedule")
    face = float(num(request["face"], minimum=0))
    coupon = float(num(request["coupon_rate"], minimum=0, maximum=1))
    text(request["currency"], 3)
    if face <= 0:
        raise ValueError("Positive face required")
    convention = request["day_count"]
    if convention == "ACT/ACT_regular":
        elapsed = (settle - previous).days / (dates[0] - previous).days
    elif convention == "30E/360":

        def days(a, b):
            return (
                (b.year - a.year) * 360 + (b.month - a.month) * 30 + min(b.day, 30) - min(a.day, 30)
            )

        elapsed = days(previous, settle) / days(previous, dates[0])
    else:
        raise ValueError("Unsupported day count")
    payment = face * coupon / frequency
    accrued = payment * elapsed
    flows = [payment + (face if i == len(dates) - 1 else 0) for i in range(len(dates))]
    periods = [1 - elapsed + i for i in range(len(dates))]
    return frequency, accrued, flows, periods, dates, settle


def priced(y, frequency, flows, periods):
    if not math.isfinite(y) or y <= -frequency:
        raise ValueError("Yield outside compounding domain")
    try:
        pv = [cf / (1 + y / frequency) ** t for cf, t in zip(flows, periods, strict=True)]
    except (OverflowError, ZeroDivisionError) as exc:
        raise ValueError("Numerical price domain exceeded") from exc
    total = math.fsum(pv)
    if not math.isfinite(total) or total <= 0:
        raise ValueError("Invalid numerical price")
    duration = math.fsum(p * t / frequency for p, t in zip(pv, periods, strict=True)) / total
    modified = duration / (1 + y / frequency)
    convexity = (
        math.fsum(
            p * t * (t + 1) / (frequency**2 * (1 + y / frequency) ** 2)
            for p, t in zip(pv, periods, strict=True)
        )
        / total
    )
    return total, duration, modified, convexity


@precision
def analyze(request):
    if isinstance(request, dict) and request.get("action") in {
        "fit-nss",
        "bootstrap-curve",
        "key-rate-duration",
    }:
        act = request["action"]
        if act == "fit-nss":
            return fit_nelson_siegel_svensson(
                request["maturities"],
                request["zero_rates"],
                use_svensson=bool(request.get("use_svensson", True)),
                eval_tenors=request.get("eval_tenors"),
            )
        if act == "bootstrap-curve":
            return {"curve": bootstrap_zero_curve(request["instruments"])}
        return key_rate_durations(
            request["cash_flows"],
            request["curve"],
            bump_bps=float(request.get("bump_bps", 1.0)),
        )

    frequency, accrued, flows, periods, dates, settle = schedule(request)
    yield_value = None
    if ("yield" in request) == ("clean_price" in request):
        raise ValueError("Supply exactly yield or clean price")
    if "yield" in request:
        yield_value = float(num(request["yield"], minimum=-1, maximum=10))
    else:
        target = float(num(request["clean_price"], minimum=0)) + accrued
        if target <= 0:
            raise ValueError("Positive dirty target required")

        # Compare in log space so long coupon schedules do not overflow the low bracket.
        def log_price(y):
            terms = [
                math.log(cf) - period * math.log1p(y / frequency)
                for cf, period in zip(flows, periods, strict=True)
                if cf > 0
            ]
            largest = max(terms)
            return largest + math.log(math.fsum(math.exp(v - largest) for v in terms))

        log_target = math.log(target)
        low, high = -0.99 * frequency, 1.0
        while log_price(high) > log_target and high < 1024:
            high *= 2
        if log_price(low) < log_target or log_price(high) > log_target:
            raise ValueError("Yield not bracketed in bounded solver")
        for _ in range(150):
            mid = (low + high) / 2
            if log_price(mid) > log_target:
                low = mid
            else:
                high = mid
        yield_value = (low + high) / 2
    dirty, duration, modified, convexity = priced(yield_value, frequency, flows, periods)
    result = {
        "currency": request["currency"],
        "yield": yield_value,
        "dirty_price": dirty,
        "clean_price": dirty - accrued,
        "accrued_interest": accrued,
        "macaulay_duration_years": duration,
        "modified_duration": modified,
        "convexity": convexity,
        "dv01": dirty * modified * 0.0001,
        "cash_flows": [
            {"date": d.isoformat(), "amount": cf, "discount_periods": t}
            for d, cf, t in zip(dates, flows, periods, strict=True)
        ],
    }
    if "curve" in request:
        knots = []
        for raw in rows(request["curve"], maximum=100):
            obj(raw, ["years", "zero_rate"])
            t = float(num(raw["years"], minimum=0))
            r = float(num(raw["zero_rate"], minimum=-1, maximum=1))
            if t <= 0:
                raise ValueError("Positive curve tenor required")
            knots.append((t, -r * t))
        if knots != sorted(set(knots)) or len({t for t, _ in knots}) != len(knots):
            raise ValueError("Ordered unique curve tenors required")
        knots = [(0.0, 0.0), *knots]
        curve_value = 0.0
        for cf, date in zip(flows, dates, strict=True):
            t = (date - settle).days / 365
            if t > knots[-1][0]:
                raise ValueError("No curve extrapolation")
            for (left, log_left), (right, log_right) in zip(knots, knots[1:], strict=False):
                if left <= t <= right:
                    curve_value += cf * math.exp(
                        log_left + (log_right - log_left) * (t - left) / (right - left)
                    )
                    break
        result["curve_dirty_price"] = curve_value
        result["curve_convention"] = (
            "continuously compounded zero rates, ACT/365F, log-discount interpolation; no credit/default model"
        )
    return result
