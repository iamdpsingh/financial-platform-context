"""Deterministic row/dataset quality gates and exact grouped reconciliations."""

import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation, localcontext
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .common import ComponentError, canonical, stamp
from .contract import Record


class Column(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["string", "decimal", "integer", "boolean", "timestamp"]
    nullable: bool = False
    minimum: str | None = None
    maximum: str | None = None
    pattern: str | None = None
    allowed: list[str] | None = None

    @model_validator(mode="after")
    def valid(self):
        if self.pattern:
            if len(self.pattern) > 128 or not re.fullmatch(
                r"\^?\[[A-Za-z0-9_\\-]+\](?:\{[0-9]{1,3}(?:,[0-9]{1,3})?\}|[+?])\$?", self.pattern
            ):
                raise ValueError("Only one simple character class with a quantifier is supported")
            re.compile(self.pattern)
        if self.minimum is not None:
            decimal(self.minimum)
        if self.maximum is not None:
            decimal(self.maximum)
        if (
            self.minimum is not None
            and self.maximum is not None
            and decimal(self.minimum) > decimal(self.maximum)
        ):
            raise ValueError("Inverted column range")
        return self


class Rules(BaseModel):
    model_config = ConfigDict(extra="forbid")
    columns: dict[str, Column]
    allow_extra: bool = False
    minimum_rows: int = Field(default=1, ge=0, le=50_000)
    unique_by: list[str] = Field(default_factory=list)
    max_age_seconds: int | None = Field(default=None, ge=0)
    publication_after_event: bool = True
    foreign_keys: dict[str, list[str]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def coherent(self):
        if (
            not self.columns
            or len(self.columns) > 100
            or not set(self.unique_by + list(self.foreign_keys)).issubset(self.columns)
        ):
            raise ValueError("Invalid quality schema")
        return self


def decimal(value):
    if isinstance(value, (bool, float)) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("Exact decimal text required")
    number = Decimal(value)
    if (
        not number.is_finite()
        or len(number.as_tuple().digits) > 38
        or abs(number.as_tuple().exponent) > 18
    ):
        raise ValueError("Decimal exceeds finite precision/scale bounds")
    return number


def validate(records, rules, *, as_of):
    rules = Rules.model_validate(rules)
    as_of = stamp(as_of)
    if not isinstance(records, list) or len(records) > 50_000:
        raise ComponentError("Dataset size limit exceeded")
    parsed, errors, keys = {}, defaultdict(list), defaultdict(list)
    for index, raw in enumerate(records):
        try:
            row = Record.model_validate(raw)
        except (ValueError, TypeError):
            errors[index].append("invalid_envelope")
            continue
        parsed[index] = row
        payload = row.payload
        if not rules.allow_extra and set(payload) - set(rules.columns):
            errors[index].append("unexpected_columns")
        for field, spec in rules.columns.items():
            value = payload.get(field)
            if value is None:
                if not spec.nullable:
                    errors[index].append(f"{field}:missing")
                continue
            try:
                if spec.type == "decimal":
                    converted = decimal(value)
                elif spec.type == "integer":
                    if (
                        isinstance(value, bool)
                        or not isinstance(value, (int, str))
                        or not re.fullmatch(r"-?[0-9]+", str(value))
                    ):
                        raise ValueError
                    converted = int(value)
                elif spec.type == "timestamp":
                    converted = stamp(value)
                elif spec.type == "boolean":
                    if type(value) is not bool:
                        raise ValueError
                    converted = value
                else:
                    if not isinstance(value, str):
                        raise ValueError
                    converted = value
                if spec.minimum is not None and decimal(converted) < decimal(spec.minimum):
                    raise ValueError
                if spec.maximum is not None and decimal(converted) > decimal(spec.maximum):
                    raise ValueError
                if spec.pattern and (
                    len(str(value)) > 256
                    or not isinstance(value, str)
                    or re.fullmatch(spec.pattern, value) is None
                ):
                    raise ValueError
                if spec.allowed is not None and str(value) not in spec.allowed:
                    raise ValueError
                if field in rules.foreign_keys and str(value) not in rules.foreign_keys[field]:
                    raise ValueError
            except (ValueError, TypeError, InvalidOperation):
                errors[index].append(f"{field}:invalid")
        if row.ingested_at > as_of or row.available_at > as_of:
            errors[index].append("future_information")
        if rules.publication_after_event and row.event_time > row.available_at:
            errors[index].append("publication_before_event")
        if rules.max_age_seconds is not None:
            age = (
                datetime.fromisoformat(as_of.replace("Z", "+00:00"))
                - datetime.fromisoformat(row.event_time.replace("Z", "+00:00"))
            ).total_seconds()
            if age > rules.max_age_seconds:
                errors[index].append("stale_record")
        if rules.unique_by and all(k in payload for k in rules.unique_by):
            keys[canonical([payload[k] for k in rules.unique_by])].append(index)
    for indices in keys.values():
        if len(indices) > 1:
            for index in indices:
                errors[index].append("duplicate_business_key")
    accepted = [row.model_dump() for index, row in parsed.items() if not errors[index]]
    rejected = [
        {
            "row": index,
            "record_id": parsed[index].record_id if index in parsed else None,
            "reasons": sorted(set(reasons)),
        }
        for index, reasons in errors.items()
        if reasons
    ]
    global_issues = [] if len(records) >= rules.minimum_rows else ["row_count_below_minimum"]
    return {
        "global_issues": global_issues,
        "passed": not rejected and not global_issues,
        "input_count": len(records),
        "accepted_count": len(accepted),
        "rejected_count": len(rejected),
        "accepted": accepted,
        "quarantine": rejected,
        "as_of": as_of,
    }


def reconcile(records, *, amount, group_by, expected):
    if (
        not group_by
        or len(set(group_by)) != len(group_by)
        or len(group_by) > 8
        or len(records) > 50_000
    ):
        raise ComponentError("Explicit reconciliation grain required")
    if not expected or len(expected) > 50_000:
        raise ComponentError("Expected reconciliation groups required")
    if (
        any("currency" in Record.model_validate(r).payload for r in records)
        and "currency" not in group_by
    ):
        raise ComponentError("Currency must be part of the reconciliation grain")
    totals = defaultdict(Decimal)
    with localcontext() as context:
        context.prec = 80
        for raw in records:
            payload = Record.model_validate(raw).payload
            if not all(k in payload for k in [*group_by, amount]):
                raise ComponentError("Missing reconciliation field")
            totals[tuple(str(payload[k]) for k in group_by)] += decimal(payload[amount])
        targets = {}
        for row in expected:
            key = tuple(str(row[k]) for k in group_by)
            if key in targets:
                raise ComponentError("Duplicate expected reconciliation group")
            targets[key] = decimal(row[amount])
        result = [
            {
                "group": dict(zip(group_by, key, strict=True)),
                "actual": str(totals.get(key, Decimal(0))),
                "expected": str(targets.get(key, Decimal(0))),
                "difference": str(totals.get(key, Decimal(0)) - targets.get(key, Decimal(0))),
                "matched": key in totals and key in targets and totals[key] == targets[key],
            }
            for key in sorted(totals.keys() | targets.keys())
        ]
    return {"passed": all(row["matched"] for row in result), "groups": result}
