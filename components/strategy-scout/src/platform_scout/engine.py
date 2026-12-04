"""Bounded deterministic hypothesis templates, not an LLM or alpha claim."""

from .common import digest, integer, num, obj, precision, rows, stamp, text
from .protocol import observations, specification


@precision
def analyze(r):
    obj(
        r, ["as_of", "symbol", "history", "evidence", "windows", "thresholds", "known_fingerprints"]
    )
    known = stamp(r["as_of"])
    symbol = text(r["symbol"])
    observations(r["history"], symbol, known)
    evidence = []
    for e in rows(r["evidence"], 100):
        obj(e, ["id", "quote", "available_at"])
        identity = text(e["id"])
        text(e["quote"], 2000)
        if stamp(e["available_at"]) >= known or identity in evidence:
            raise ValueError("Unique previously known evidence required")
        evidence.append(identity)
    windows = sorted({integer(v, 1, 500) for v in rows(r["windows"], 20)})
    thresholds = sorted({num(v, 0, 1) for v in rows(r["thresholds"], 20)})
    known_ids = {text(v, 64) for v in rows(r["known_fingerprints"], 10000, empty=True)}
    candidates = []
    for mode in ["trend", "reversion"]:
        for window in windows:
            for threshold in thresholds:
                threshold = threshold.normalize() if threshold else num("0")
                spec = {
                    "schema": "strategy-v1",
                    "name": f"{mode}-{window}-{threshold}",
                    "symbol": symbol,
                    "mode": mode,
                    "window": window,
                    "threshold": str(threshold),
                    "max_units": 1,
                    "max_order_units": 1,
                    "cost_bps": "1",
                    "timing": "close_to_next_event",
                    "route": "simulation",
                }
                specification(spec)
                fingerprint = digest(
                    {"symbol": symbol, "mode": mode, "window": window, "threshold": str(threshold)}
                )
                if fingerprint not in known_ids:
                    candidates.append(
                        {
                            "fingerprint": fingerprint,
                            "spec": spec,
                            "evidence_ids": sorted(evidence),
                            "assumption": "Hypothetical trailing-price rule; evidence does not prove predictive skill",
                        }
                    )
    return {
        "as_of": known,
        "candidates": candidates,
        "novelty_rule": "Exact symbol/mode/window/decimal-threshold template fingerprint; no semantic novelty claim",
    }
