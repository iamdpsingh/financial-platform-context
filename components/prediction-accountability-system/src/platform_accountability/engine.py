"""Immutable actual-time preregistration, explicit matured outcomes and auditable scoring."""

import os
from datetime import UTC, datetime

from .common import num, obj, precision, stamp, text
from .journal import Journal


class Accountability:
    def __init__(self, root, clock=None):
        self.clock = clock or (lambda: datetime.now(UTC))
        self.journal = Journal(root, 66, self.clock)

    def register(self, forecast):
        obj(forecast, ["id", "entity", "target_at", "kind", "value", "lower", "upper", "citation"])
        text(forecast["id"])
        text(forecast["entity"])
        text(forecast["citation"], 2048)
        target = stamp(forecast["target_at"])
        value = num(forecast["value"])
        kind = forecast["kind"]
        if kind not in {"numeric", "binary"}:
            raise ValueError("Numeric or binary forecast required")
        if kind == "binary" and not 0 <= value <= 1:
            raise ValueError("Probability outside [0,1]")
        lower = None if forecast["lower"] is None else num(forecast["lower"])
        upper = None if forecast["upper"] is None else num(forecast["upper"])
        if (
            (lower is None) != (upper is None)
            or lower is not None
            and not lower <= value <= upper
            or kind == "binary"
            and lower is not None
        ):
            raise ValueError("Invalid numeric prediction interval")
        now = stamp(self.clock().isoformat())
        records = self.journal.known(now)
        existing = next((r for r in records if r["id"] == "forecast:" + forecast["id"]), None)
        if existing:
            if existing["payload"]["forecast"] != forecast:
                raise ValueError("Forecast cannot be silently edited")
            return {
                "registered_at": existing["captured_at"],
                "duplicate": True,
                "id": forecast["id"],
            }
        if target <= now:
            raise ValueError("Preregistration must precede target time")
        try:
            receipt = self.journal.append(
                [
                    {
                        "id": "forecast:" + forecast["id"],
                        "available_at": now,
                        "payload": {"type": "forecast", "forecast": forecast},
                    }
                ],
                deadline=target,
            )[0]
        except ValueError:
            # A concurrent identical writer may have committed between the read and lock.
            existing = next(
                (
                    r
                    for r in self.journal.known(stamp(self.clock().isoformat()))
                    if r["id"] == "forecast:" + forecast["id"]
                ),
                None,
            )
            if existing is None or existing["payload"]["forecast"] != forecast:
                raise
            return {
                "id": forecast["id"],
                "registered_at": existing["captured_at"],
                "duplicate": True,
            }
        return {
            "id": forecast["id"],
            "registered_at": receipt["captured_at"],
            "duplicate": receipt["duplicate"],
        }

    def outcome(self, outcome):
        obj(outcome, ["id", "forecast_id", "observed_at", "available_at", "value", "citation"])
        text(outcome["id"])
        text(outcome["citation"], 2048)
        now = stamp(self.clock().isoformat())
        available = stamp(outcome["available_at"])
        observed = stamp(outcome["observed_at"])
        value = num(outcome["value"])
        records = self.journal.known(now)
        forecast = next(
            (
                r["payload"]["forecast"]
                for r in records
                if r["id"] == "forecast:" + outcome["forecast_id"]
            ),
            None,
        )
        if (
            forecast is None
            or observed != stamp(forecast["target_at"])
            or available < observed
            or available > now
            or observed > now
        ):
            raise ValueError("Known matured target outcome required")
        if forecast["kind"] == "binary" and value not in (0, 1):
            raise ValueError("Binary outcome must be 0 or 1")
        return self.journal.append(
            [
                {
                    "id": "outcome:" + outcome["id"],
                    "available_at": available,
                    "payload": {"type": "outcome", "outcome": outcome},
                }
            ]
        )[0]

    def score(self, known_at, policy):
        if policy not in {"first", "latest"}:
            raise ValueError("Explicit outcome-revision policy required")
        known = stamp(known_at)
        now = stamp(self.clock().isoformat())
        if known > now:
            raise ValueError("Scoring cutoff cannot precede future information")
        records = self.journal.known(known)
        forecasts = [
            {**r["payload"], "registered_at": r["captured_at"]}
            for r in records
            if r["payload"]["type"] == "forecast"
        ]
        outcomes = {}
        for r in records:
            if r["payload"]["type"] != "outcome":
                continue
            o = r["payload"]["outcome"]
            key = o["forecast_id"]
            previous = outcomes.get(key)
            if previous and stamp(o["available_at"]) == stamp(previous["available_at"]):
                raise ValueError("Ambiguous outcome revision")
            if previous is None or (
                (stamp(o["available_at"]) < stamp(previous["available_at"]))
                if policy == "first"
                else (stamp(o["available_at"]) > stamp(previous["available_at"]))
            ):
                outcomes[key] = o
        result = []
        for record in forecasts:
            f = record["forecast"]
            outcome = outcomes.get(f["id"])
            state = (
                "pending"
                if stamp(f["target_at"]) > known
                else "missing_outcome"
                if outcome is None
                else "scored"
            )
            actual = None if outcome is None else num(outcome["value"])
            prediction = num(f["value"])
            error = None if actual is None else prediction - actual
            result.append(
                {
                    "forecast": f,
                    "registered_at": record["registered_at"],
                    "state": state,
                    "outcome": outcome,
                    "absolute_error": None
                    if error is None or f["kind"] != "numeric"
                    else str(abs(error)),
                    "squared_error": None if error is None else str(error * error),
                    "brier_score": None
                    if error is None or f["kind"] != "binary"
                    else str(error * error),
                    "interval_covered": None
                    if actual is None or f["lower"] is None
                    else num(f["lower"]) <= actual <= num(f["upper"]),
                }
            )
        return {
            "forecasts": result,
            "outcome_revision_policy": policy,
            "limitation": "actual local registration/capture times, not externally notarized; filesystem/clock owner trusted, no silent backdating in request schema",
        }


@precision
def analyze(request):
    obj(request, ["action"], ["forecast", "outcome", "known_at", "outcome_revision_policy"])
    system = Accountability(os.environ.get("ACCOUNTABILITY_ROOT", ".local/accountability"))
    if request["action"] == "register":
        return system.register(request["forecast"])
    if request["action"] == "outcome":
        return system.outcome(request["outcome"])
    if request["action"] == "score":
        return system.score(request["known_at"], request["outcome_revision_policy"])
    raise ValueError("Unknown action")
