"""Explicit annual end-period FCFF DCF and auditable EV/EBITDA comparables."""

from decimal import Decimal

from .common import num, obj, precision, rows, text


def dcf(request):
    obj(
        request,
        ["currency", "cash_flows", "discount_rate", "terminal_growth", "cash", "debt", "shares"],
        ["label"],
    )
    currency = text(request["currency"], 3)
    if len(currency) != 3 or not currency.isupper():
        raise ValueError("ISO currency required")
    cash_flows = [num(v) for v in rows(request["cash_flows"], maximum=50)]
    rate = num(request["discount_rate"], minimum=0, maximum=1)
    growth = num(request["terminal_growth"], minimum=Decimal("-.2"), maximum=Decimal(".2"))
    if rate <= growth or growth <= -1:
        raise ValueError("Terminal growth must be below discount rate")
    cash = num(request["cash"], minimum=0)
    debt = num(request["debt"], minimum=0)
    shares = num(request["shares"], minimum=0)
    if shares <= 0:
        raise ValueError("Positive diluted shares required")
    discounted = [cf / (1 + rate) ** i for i, cf in enumerate(cash_flows, 1)]
    terminal = cash_flows[-1] * (1 + growth) / (rate - growth)
    pv_terminal = terminal / (1 + rate) ** len(cash_flows)
    enterprise = sum(discounted, Decimal(0)) + pv_terminal
    equity = enterprise + cash - debt
    return {
        "currency": currency,
        "discounted_cash_flows": [str(x) for x in discounted],
        "terminal_value": str(terminal),
        "terminal_present_value": str(pv_terminal),
        "enterprise_value": str(enterprise),
        "equity_value": str(equity),
        "per_share": str(equity / shares),
        "terminal_fraction": None if enterprise == 0 else str(pv_terminal / enterprise),
        "convention": "annual end-period nominal FCFF discounted at nominal WACC; all values in same currency/base unit",
    }


def comparables(request):
    obj(request, ["currency", "sector", "peers", "target_ebitda"])
    text(request["sector"])
    currency = text(request["currency"], 3)
    target = num(request["target_ebitda"], minimum=0)
    multiples = []
    excluded = []
    names = set()
    for peer in rows(request["peers"], maximum=200):
        obj(peer, ["id", "currency", "sector", "enterprise_value", "ebitda", "citation"])
        identity = text(peer["id"])
        text(peer["citation"], 2048)
        if identity in names:
            raise ValueError("Duplicate peer")
        names.add(identity)
        ev = num(peer["enterprise_value"])
        ebitda = num(peer["ebitda"])
        reason = (
            "currency_mismatch"
            if peer["currency"] != currency
            else "sector_mismatch"
            if peer["sector"] != request["sector"]
            else "nonpositive_multiple_inputs"
            if ebitda <= 0 or ev <= 0
            else None
        )
        if reason:
            excluded.append({"id": identity, "reason": reason})
            continue
        multiples.append((ev / ebitda, identity, peer["citation"]))
    if not multiples:
        raise ValueError("No eligible peers")
    multiples.sort()
    n = len(multiples)
    median = (
        multiples[n // 2][0] if n % 2 else (multiples[n // 2 - 1][0] + multiples[n // 2][0]) / 2
    )
    return {
        "currency": currency,
        "median_ev_ebitda": str(median),
        "implied_enterprise_value": str(median * target),
        "included": [{"id": i, "multiple": str(m), "citation": c} for m, i, c in multiples],
        "excluded": excluded,
    }


@precision
def analyze(request):
    obj(request, ["action"], ["assumptions", "rates", "growths", "comparables"])
    if request["action"] == "comparables":
        return comparables(request["comparables"])
    if request["action"] == "dcf":
        return dcf(request["assumptions"])
    if request["action"] != "sensitivity":
        raise ValueError("Unknown valuation action")
    rates = rows(request["rates"], maximum=20)
    growths = rows(request["growths"], maximum=20)
    result = []
    # Entire grid validates before a result is emitted; invalid r<=g cells are explicit.
    dcf(request["assumptions"])
    for rate in rates:
        for growth in growths:
            r = num(rate, minimum=0, maximum=1)
            g = num(growth, minimum=Decimal("-.2"), maximum=Decimal(".2"))
            result.append(
                {
                    "discount_rate": str(r),
                    "terminal_growth": str(g),
                    "result": dcf(
                        {
                            **request["assumptions"],
                            "discount_rate": str(r),
                            "terminal_growth": str(g),
                        }
                    )
                    if r > g
                    else None,
                    "reason": None if r > g else "growth_not_below_discount",
                }
            )
    return {"scenarios": result}
