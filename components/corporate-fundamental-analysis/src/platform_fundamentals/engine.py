"""Explicit company-period statements and conservative comparability checks."""

from .common import day, num, obj, precision, rows, stamp, text

FIELDS = {
    "revenue",
    "cost_of_revenue",
    "operating_income",
    "net_income",
    "assets",
    "liabilities",
    "equity",
    "cash",
    "debt",
    "current_assets",
    "current_liabilities",
    "operating_cash_flow",
    "capex",
    "shares",
}


def statement(raw, known_at):
    obj(
        raw,
        [
            "entity",
            "period_start",
            "period_end",
            "currency",
            "available_at",
            "captured_at",
            "revision",
            "values",
            "citations",
        ],
    )
    text(raw["entity"])
    text(raw["currency"], 3)
    if len(raw["currency"]) != 3 or not raw["currency"].isupper():
        raise ValueError("Currency required")
    start, end = day(raw["period_start"]), day(raw["period_end"])
    if not 1 <= (end - start).days + 1 <= 550:
        raise ValueError("Invalid fiscal duration")
    available, captured = stamp(raw["available_at"]), stamp(raw["captured_at"])
    if captured < available:
        raise ValueError("Capture precedes publication")
    revision = raw["revision"]
    text(revision)
    obj(raw["values"], [], FIELDS)
    obj(raw["citations"], raw["values"])
    values = {k: num(v) if v is not None else None for k, v in raw["values"].items()}
    for k, v in values.items():
        if v is not None:
            text(raw["citations"][k], 2048)
        if (
            k
            in {
                "revenue",
                "assets",
                "cash",
                "debt",
                "shares",
                "current_assets",
                "current_liabilities",
                "capex",
            }
            and v is not None
            and v < 0
        ):
            raise ValueError("Negative stock/revenue or capex outside convention")
    return (
        {
            **raw,
            "days": (end - start).days + 1,
            "values": values,
            "available_at": available,
            "captured_at": captured,
        }
        if max(available, captured) <= known_at
        else None
    )


def ratios(s):
    v = s["values"]
    missing = []

    def ratio(name, a, b):
        if a is None or b is None or b <= 0:
            missing.append(name)
            return None
        return str(a / b)

    def field(k):
        return v.get(k)

    def minus(a, b):
        return None if field(a) is None or field(b) is None else field(a) - field(b)

    metrics = {
        "gross_margin": ratio(
            "gross_margin", minus("revenue", "cost_of_revenue"), field("revenue")
        ),
        "operating_margin": ratio("operating_margin", field("operating_income"), field("revenue")),
        "net_margin": ratio("net_margin", field("net_income"), field("revenue")),
        "current_ratio": ratio(
            "current_ratio", field("current_assets"), field("current_liabilities")
        ),
        "debt_to_equity": ratio("debt_to_equity", field("debt"), field("equity")),
        "eps": ratio("eps", field("net_income"), field("shares")),
    }
    metrics["free_cash_flow"] = (
        None
        if minus("operating_cash_flow", "capex") is None
        else str(minus("operating_cash_flow", "capex"))
    )
    balance = minus("assets", "liabilities")
    return {
        "entity": s["entity"],
        "period_start": s["period_start"],
        "period_end": s["period_end"],
        "currency": s["currency"],
        "revision": s["revision"],
        "metrics": metrics,
        "unavailable_ratios": missing,
        "balance_residual": None
        if balance is None or field("equity") is None
        else str(balance - field("equity")),
        "citations": s["citations"],
    }


@precision
def analyze(request):
    obj(request, ["statements", "known_at"])
    cutoff = stamp(request["known_at"])
    selected = {}
    seen = set()
    for raw in rows(request["statements"]):
        s = statement(raw, cutoff)
        if s is None:
            continue
        identity = (s["entity"], s["period_start"], s["period_end"], s["revision"])
        if identity in seen:
            raise ValueError("Duplicate statement revision")
        seen.add(identity)
        key = identity[:3]
        if key in selected and (s["available_at"], s["captured_at"]) == (
            selected[key]["available_at"],
            selected[key]["captured_at"],
        ):
            raise ValueError("Ambiguous simultaneous revisions")
        if key not in selected or (s["available_at"], s["captured_at"]) > (
            selected[key]["available_at"],
            selected[key]["captured_at"],
        ):
            selected[key] = s
    ordered = sorted(
        selected.values(), key=lambda s: (s["entity"], s["period_end"], s["period_start"])
    )
    comparisons = []
    for old, new in zip(ordered, ordered[1:], strict=False):
        if old["entity"] != new["entity"]:
            continue
        reason = None
        if old["currency"] != new["currency"]:
            reason = "currency_mismatch"
        elif abs(old["days"] - new["days"]) > 7 or day(new["period_start"]) <= day(
            old["period_end"]
        ):
            reason = "incomparable_fiscal_periods"
        previous, current = old["values"].get("revenue"), new["values"].get("revenue")
        growth = (
            None
            if reason or previous is None or current is None or previous <= 0
            else str(current / previous - 1)
        )
        comparisons.append(
            {
                "entity": new["entity"],
                "from": old["period_end"],
                "to": new["period_end"],
                "revenue_growth": growth,
                "reason": reason,
            }
        )
    return {"statements": [ratios(s) for s in ordered], "comparisons": comparisons}
