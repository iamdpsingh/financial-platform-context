"""Compile a precise supplied hypothesis into the allowlisted strategy contract."""

from .common import digest, obj, precision, rows, text
from .optimizer import optimize_strategy_parameters
from .protocol import specification


@precision
def analyze(r):
    if isinstance(r, dict) and r.get("mode") == "optimize":
        return optimize_strategy_parameters(
            r["returns"],
            r["signal"],
            cost_bps=float(r.get("cost_bps", 1.0)),
            max_leverage=float(r.get("max_leverage", 1.0)),
        )

    obj(r, ["hypothesis", "evidence_ids", "spec"])
    text(r["hypothesis"], 2000)
    references = [text(v) for v in rows(r["evidence_ids"], 100)]
    if len(references) != len(set(references)):
        raise ValueError("Unique evidence references required")
    sha = specification(r["spec"])
    return {
        "spec": r["spec"],
        "spec_sha256": sha,
        "hypothesis_sha256": digest(r["hypothesis"]),
        "evidence_ids": references,
        "status": "specified",
        "supported": "Single-symbol whole-unit long/flat trend or reversion, previous-price mean, next-event simulation",
    }
