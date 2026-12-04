"""Brinson–Fachler period decomposition and exact telescoping multi-period linking."""

from .common import day, num, obj, precision, rows, text


@precision
def analyze(request):
    obj(request, ["periods"])
    results = []
    previous = None
    for period in rows(request["periods"], maximum=1000):
        obj(period, ["date", "sectors", "fee_return", "cash_flow"])
        date = day(period["date"]).isoformat()
        fee = num(period["fee_return"], minimum=0)
        flow = num(period["cash_flow"])
        if previous is not None and date <= previous or flow != 0:
            raise ValueError("Ordered subperiods split at external cash flows required")
        previous = date
        sectors = rows(period["sectors"], maximum=100)
        seen = set()
        wp = wb = num("0")
        rp = rb = num("0")
        prepared = []
        for sector in sectors:
            obj(
                sector,
                [
                    "id",
                    "portfolio_weight",
                    "benchmark_weight",
                    "portfolio_local_return",
                    "benchmark_local_return",
                    "portfolio_fx_return",
                    "benchmark_fx_return",
                ],
            )
            identity = text(sector["id"])
            p = num(sector["portfolio_weight"], minimum=0, maximum=1)
            b = num(sector["benchmark_weight"], minimum=0, maximum=1)
            pl = num(sector["portfolio_local_return"], minimum=-1)
            bl = num(sector["benchmark_local_return"], minimum=-1)
            pf = num(sector["portfolio_fx_return"], minimum=-1)
            bf = num(sector["benchmark_fx_return"], minimum=-1)
            if identity in seen:
                raise ValueError("Duplicate attribution sector")
            seen.add(identity)
            pr = (1 + pl) * (1 + pf) - 1
            br = (1 + bl) * (1 + bf) - 1
            wp += p
            wb += b
            rp += p * pr
            rb += b * br
            prepared.append((identity, p, b, pr, br))
        if abs(wp - 1) > num("1e-12") or abs(wb - 1) > num("1e-12") or rp - fee <= -1 or rb <= -1:
            raise ValueError("Fully invested comparable subperiod weights/returns required")
        effects = []
        for identity, p, b, pr, br in prepared:
            effects.append(
                {
                    "sector": identity,
                    "allocation": (p - b) * (br - rb),
                    "selection": b * (pr - br),
                    "interaction": (p - b) * (pr - br),
                }
            )
        allocation = sum((e["allocation"] for e in effects), num("0"))
        selection = sum((e["selection"] for e in effects), num("0"))
        interaction = sum((e["interaction"] for e in effects), num("0"))
        active = rp - fee - rb
        residual = active - allocation - selection - interaction + fee
        results.append(
            {
                "date": date,
                "portfolio_return": rp - fee,
                "benchmark_return": rb,
                "effects": {
                    "allocation": allocation,
                    "selection": selection,
                    "interaction": interaction,
                    "fees": -fee,
                },
                "residual": residual,
                "sector_effects": effects,
            }
        )
    portfolio_growth = benchmark_growth = num("1")
    linked = {k: num("0") for k in ["allocation", "selection", "interaction", "fees"]}
    for index, period in enumerate(results):
        future_benchmark = num("1")
        for future in results[index + 1 :]:
            future_benchmark *= 1 + future["benchmark_return"]
        factor = portfolio_growth * future_benchmark
        for k in linked:
            linked[k] += period["effects"][k] * factor
        portfolio_growth *= 1 + period["portfolio_return"]
        benchmark_growth *= 1 + period["benchmark_return"]
    active = portfolio_growth - benchmark_growth
    return {
        "periods": [
            {
                **p,
                "portfolio_return": str(p["portfolio_return"]),
                "benchmark_return": str(p["benchmark_return"]),
                "residual": str(p["residual"]),
                "effects": {k: str(v) for k, v in p["effects"].items()},
                "sector_effects": [
                    {k: str(v) if k != "sector" else v for k, v in e.items()}
                    for e in p["sector_effects"]
                ],
            }
            for p in results
        ],
        "linked_effects": {k: str(v) for k, v in linked.items()},
        "cumulative_portfolio_return": str(portfolio_growth - 1),
        "cumulative_benchmark_return": str(benchmark_growth - 1),
        "cumulative_active_return": str(active),
        "linking_residual": str(active - sum(linked.values(), num("0"))),
        "convention": "Brinson–Fachler local+FX compounded sector returns, fees additive; telescoping prior-portfolio/future-benchmark linking, no unsplit external cash flows",
    }
