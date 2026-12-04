from datetime import timedelta

import pytest

from platform_command.common import digest
from platform_command.engine import Centre


def snapshot(now, component=62):
    payload = {"text": "<script>alert('synthetic')</script>", "value": "1765"}
    return {
        "action": "ingest",
        "id": "ingest" + str(component),
        "snapshot": {
            "component_id": component,
            "name": "Synthetic component",
            "observed_at": now().isoformat(),
            "status": "healthy",
            "payload": payload,
            "source_sha256": digest(payload),
        },
    }


def test_authorization_freshness_degraded_outage_and_no_hidden_payloads(tmp_path, clock):
    values, now = clock
    root = tmp_path / "state"
    s = Centre(root, now)
    s.handle(
        {
            "action": "configure",
            "id": "config",
            "policies": [{"principal": "reader", "components": [62]}],
            "max_age_seconds": 5,
        }
    )
    s.handle(snapshot(now))
    hidden = snapshot(now, 75)
    hidden["snapshot"]["payload"] = {"private": "hidden"}
    hidden["snapshot"]["source_sha256"] = digest(hidden["snapshot"]["payload"])
    s.handle(hidden)
    reader = Centre(root, now, "reader")
    view = reader.handle({"action": "view"})
    assert (
        len(view["components"]) == 1
        and view["components"][0]["component_id"] == 62
        and view["counts"]["healthy"] == 1
    )
    with pytest.raises(ValueError):
        reader.handle({"action": "snapshot"})
    with pytest.raises(ValueError):
        reader.handle(snapshot(now, 74))
    with pytest.raises(ValueError):
        Centre(root, now, "unknown").handle({"action": "view"})
    reader.handle(
        {"action": "access", "id": "access", "path": "/", "subject": "reader", "outcome": "allowed"}
    )
    with pytest.raises(ValueError):
        reader.handle(
            {
                "action": "access",
                "id": "forged",
                "path": "/",
                "subject": "owner",
                "outcome": "allowed",
            }
        )
    values[0] += timedelta(seconds=6)
    assert reader.handle({"action": "view"})["counts"]["stale"] == 1
    newer = snapshot(now)
    newer["id"] = "newer"
    newer["snapshot"]["status"] = "unavailable"
    s.handle(newer)
    assert reader.handle({"action": "view"})["counts"]["unavailable"] == 1
    with pytest.raises(ValueError):
        s.handle({**snapshot(now), "id": "conflict"})
    bad = snapshot(now, 63)
    bad["snapshot"]["source_sha256"] = "wrong"
    with pytest.raises(ValueError):
        s.handle(bad)
    with pytest.raises(ValueError):
        s.handle(
            {
                "action": "configure",
                "id": "duplicate",
                "policies": [{"principal": "owner", "components": []}],
                "max_age_seconds": 5,
            }
        )
    with pytest.raises(ValueError):
        s.handle(
            {
                "action": "access",
                "id": "bad",
                "path": "/",
                "subject": "unknown",
                "outcome": "rawsecret",
            }
        )


def test_access_event_bound_is_explicit(tmp_path, clock):
    _, now = clock
    s = Centre(tmp_path / "state", now)
    # Seed a full retained prefix in one trusted transaction, then exercise its real boundary.
    s.store.apply(
        {"id": "seed"}, lambda state, c: state.update(events=[{"at": "synthetic"}] * 1000) or {}
    )
    s.handle(
        {"action": "access", "id": "one", "subject": "owner", "path": "/", "outcome": "allowed"}
    )
    state = s.store.snapshot()["state"]
    assert len(state["events"]) == 1000 and state["dropped_events"] == 1
