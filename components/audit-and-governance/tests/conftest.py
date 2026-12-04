from datetime import UTC, datetime

import pytest

from platform_audit.ledger import Ledger
from platform_audit.models import Event


@pytest.fixture
def ledger(tmp_path):
    return Ledger.initialize(tmp_path / "audit.db", tmp_path / "audit.key")


def event(event_id="event-1", **changes):
    body = dict(
        event_id=event_id,
        component_id=76,
        kind="audit",
        actor="researcher",
        action="record",
        resource="dataset",
        occurred_at=datetime(2026, 12, 3, tzinfo=UTC),
    )
    body.update(changes)
    return Event(**body)


def source_row(event_id=1, **changes):
    body = dict(
        id=event_id,
        occurred=1_800_000_000.0,
        actor="admin",
        action="login",
        resource="*",
        outcome="allowed",
    )
    body.update(changes)
    return body
