"""Local preregistration, holdout integrity and paired one-sided IID t tests."""

import math
from decimal import Decimal

from scipy import stats

from .common import day, digest, integer, num, obj, rows, stamp, text
from .cv_metrics import combinatorial_purged_cv_pbo, deflated_sharpe_ratio, purged_kfold_splits
from .runtime import Runtime


class Validator(Runtime):
    COMPONENT = 38
    SHORT = "validator"
    INITIAL = {"plans": {}, "claimed_holdouts": {}}
    OPTIONS = [
        "plan_id",
        "strategy_sha256",
        "holdout_sha256",
        "holdout_available_at",
        "training_end",
        "family_size",
        "alpha",
        "observations",
    ]

    def transition(self, state, c):
        # Capture one admission instant after Store has acquired its write lock.
        # Validation, stored provenance and the returned receipt must agree.
        admitted_at = self.now()
        action = c["action"]
        identity = text(c["plan_id"])
        if action == "register":
            obj(
                c,
                [
                    "action",
                    "id",
                    "plan_id",
                    "strategy_sha256",
                    "holdout_sha256",
                    "holdout_available_at",
                    "training_end",
                    "family_size",
                    "alpha",
                ],
                ["expected_revision"],
            )
            strategy = text(c["strategy_sha256"], 64)
            holdout = text(c["holdout_sha256"], 64)
            if any(
                len(v) != 64 or any(ch not in "0123456789abcdef" for ch in v)
                for v in [strategy, holdout]
            ):
                raise ValueError("SHA-256 digests required")
            available = stamp(c["holdout_available_at"])
            if (
                identity in state["plans"]
                or holdout in state["claimed_holdouts"]
                or available <= admitted_at
            ):
                raise ValueError("New preregistered future-available holdout required")
            day(c["training_end"])
            family = integer(c["family_size"], 1, 1000000)
            alpha = num(c["alpha"], Decimal("0.000001"), Decimal("0.1"))
            state["plans"][identity] = {
                "strategy_sha256": strategy,
                "holdout_sha256": holdout,
                "available_at": available,
                "training_end": c["training_end"],
                "family_size": family,
                "alpha": str(alpha),
                "registered_at": admitted_at,
                "evaluation": None,
            }
            state["claimed_holdouts"][holdout] = identity
            return {"plan_id": identity, "registered_at": admitted_at}
        obj(c, ["action", "id", "plan_id", "observations"], ["expected_revision"])
        if action != "evaluate" or identity not in state["plans"]:
            raise ValueError("Registered plan required")
        plan = state["plans"][identity]
        if (
            plan["evaluation"] is not None
            or admitted_at < plan["available_at"]
            or digest(c["observations"]) != plan["holdout_sha256"]
        ):
            raise ValueError("Immutable matured matching holdout required")
        values = []
        previous = day(plan["training_end"])
        for row in rows(c["observations"], 10000):
            obj(row, ["date", "strategy_net_return", "baseline_return"])
            current = day(row["date"])
            if current <= previous:
                raise ValueError("Untouched nonoverlapping ordered holdout dates required")
            previous = current
            # The declared availability gate must be no earlier than each observation date.
            if current.isoformat() > plan["available_at"][:10]:
                raise ValueError("Future holdout observation")
            values.append(
                float(num(row["strategy_net_return"], -1, 10) - num(row["baseline_return"], -1, 10))
            )
        if len(values) < 10:
            raise ValueError("At least ten paired holdout observations required")
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
        if variance <= 0:
            result = {
                "passed": False,
                "status": "insufficient_variance",
                "mean_excess": mean,
                "sample_size": len(values),
            }
        else:
            se = math.sqrt(variance / len(values))
            test = stats.ttest_1samp(values, 0, alternative="greater", nan_policy="raise")
            p = min(1, float(test.pvalue) * plan["family_size"])
            cutoff = float(
                stats.t.ppf(1 - float(plan["alpha"]) / (2 * plan["family_size"]), len(values) - 1)
            )
            if not all(math.isfinite(v) for v in [mean, se, p, cutoff, float(test.statistic)]):
                raise ValueError("Nonfinite statistical result")
            result = {
                "passed": p <= float(plan["alpha"]) and mean > 0,
                "status": "evaluated",
                "mean_excess": mean,
                "sample_size": len(values),
                "t_statistic": float(test.statistic),
                "adjusted_p_value": p,
                "family_size": plan["family_size"],
                "simultaneous_mean_interval": [mean - cutoff * se, mean + cutoff * se],
            }
        result.update(
            {
                "strategy_sha256": plan["strategy_sha256"],
                "holdout_sha256": plan["holdout_sha256"],
                "observed_at": admitted_at,
                "assumptions": "Paired IID normally distributed net excess returns; declared trial family. Hash/clock gates do not prove operator blindness or unseen external trials.",
            }
        )
        plan["evaluation"] = result
        return result


def analyze(request):
    if isinstance(request, dict) and request.get("action") in {
        "purged-kfold",
        "deflated-sharpe",
        "cpcv-pbo",
    }:
        act = request["action"]
        if act == "purged-kfold":
            return {
                "splits": purged_kfold_splits(
                    int(request["n_samples"]),
                    n_splits=int(request.get("n_splits", 5)),
                    purge_gap=int(request.get("purge_gap", 2)),
                    embargo_count=int(request.get("embargo_count", 1)),
                )
            }
        if act == "deflated-sharpe":
            return deflated_sharpe_ratio(
                request["returns"],
                n_trials=int(request["n_trials"]),
                periods_per_year=int(request.get("periods_per_year", 252)),
            )
        return combinatorial_purged_cv_pbo(
            request["strategy_returns"],
            n_groups=int(request.get("n_groups", 6)),
            k_test=int(request.get("k_test", 2)),
            purge_gap=int(request.get("purge_gap", 1)),
        )
    return Validator().handle(request)
