import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from platform_events.broker import Broker, Event, LeaseLost, captured_event
from platform_events.captured import make_record
from platform_events.cli import main
from platform_events.common import ComponentError


def event(identifier="one", amount="0.10", second=0, key="account-a"):
    return {
        "id": identifier,
        "source": "urn:synthetic",
        "type": "payment.recorded",
        "time": f"2026-01-01T00:{second // 60:02d}:{second % 60:02d}Z",
        "partitionkey": key,
        "data": {"amount": amount, "currency": "USD"},
    }


@pytest.fixture
def env(tmp_path):
    clock = [100.0]
    broker = Broker(tmp_path / "events.db", clock=lambda: clock[0])
    broker.topic("facts")
    return broker, clock


def test_publication_dedupe_atomic_conflicts_and_backpressure(env):
    broker, _ = env
    assert broker.publish("facts", [event()])[0] == {
        "partition": 0,
        "offset": 0,
        "duplicate": False,
    }
    assert broker.publish("facts", [event()])[0]["duplicate"]
    with pytest.raises(ComponentError):
        broker.publish("facts", [event("new"), event(amount="different")])
    assert broker.publish("facts", [event("new")])[0]["offset"] == 1
    broker.topic("small", capacity=1)
    broker.publish("small", [event()])
    with pytest.raises(ComponentError):
        broker.publish("small", [event("full")])
    assert broker.publish("small", [event()])[0]["duplicate"]


def test_fenced_expired_claim_restart_and_nack_dead_letter(env):
    broker, clock = env
    broker.publish("facts", [event()])
    broker.group("facts", "reader")
    first = broker.claim("facts", "reader", "worker-a", lease_seconds=1)[0]
    assert broker.claim("facts", "reader", "worker-b") == []
    clock[0] += 1
    restarted = Broker(broker.db.path, clock=lambda: clock[0])
    second = restarted.claim("facts", "reader", "worker-b")[0]
    assert first["token"] != second["token"]
    for operation in [
        broker.ack,
        lambda receipt: broker.reduce_sum(receipt, amount="amount", keys=["currency"]),
    ]:
        with pytest.raises(LeaseLost):
            operation(first)
    restarted.nack(second)
    assert restarted.claim("facts", "reader", "worker-c") == []
    clock[0] += 1
    third = restarted.claim("facts", "reader", "worker-c")[0]
    restarted.nack(third)
    assert restarted.inspect("dead_letters")[0]["reason"] == "handler_failed"
    assert restarted.inspect()[0]["next_offset"] == 1


def test_exhausted_crashed_deliveries_advance_only_with_dlq(env):
    broker, clock = env
    broker.topic("crash", max_attempts=1)
    broker.publish("crash", [event()])
    broker.group("crash", "reader")
    broker.claim("crash", "reader", "worker-a", lease_seconds=1)
    clock[0] += 1
    assert broker.claim("crash", "reader", "worker-b") == []
    assert broker.inspect("dead_letters", "crash", "reader")[0]["reason"] == "attempts_exhausted"


def test_partition_order_and_concurrent_claims(env):
    broker, _ = env
    broker.topic("partitioned", partitions=4)
    receipts = broker.publish("partitioned", [event(str(i), key="same") for i in range(5)])
    assert len({r["partition"] for r in receipts}) == 1 and [r["offset"] for r in receipts] == list(
        range(5)
    )
    broker.group("partitioned", "reader")
    with ThreadPoolExecutor(max_workers=4) as pool:
        claims = list(pool.map(lambda i: broker.claim("partitioned", "reader", f"w{i}"), range(4)))
    assert sum(len(c) for c in claims) == 1
    claim = next(c[0] for c in claims if c)
    broker.ack(claim)
    assert broker.claim("partitioned", "reader", "next")[0]["offset"] == 1


def test_transactional_decimal_windows_lateness_and_replay(env):
    broker, _ = env
    events = [
        event("first", "0.10", 60),
        event("newer", "0.20", 121),
        event("within", "0.20", 100),
        event("too-late", "999", 60),
        event("advance", "1.00", 180),
    ]
    broker.publish("facts", events)
    broker.group("facts", "sum")
    outcomes = []
    while True:
        claims = broker.claim("facts", "sum", "worker")
        if not claims:
            break
        outcomes.append(
            broker.reduce_sum(
                claims[0], amount="amount", keys=["currency"], width_seconds=60, lateness_seconds=30
            )
        )
        with pytest.raises(LeaseLost):
            broker.ack(claims[0])
    assert [o["disposition"] for o in outcomes] == [
        "processed",
        "processed",
        "processed",
        "late",
        "processed",
    ]
    windows = broker.inspect("windows", "facts", "sum")
    assert next(w for w in windows if w["total"] == "0.30")["closed"]
    assert broker.inspect("dead_letters")[0]["reason"] == "late_event"
    broker.group("facts", "replay")
    while True:
        claims = broker.claim("facts", "replay", "worker")
        if not claims:
            break
        broker.reduce_sum(
            claims[0], amount="amount", keys=["currency"], width_seconds=60, lateness_seconds=30
        )
    assert sorted(
        (w["start_us"], w["count"], w["total"]) for w in broker.inspect("windows", "facts", "sum")
    ) == sorted(
        (w["start_us"], w["count"], w["total"])
        for w in broker.inspect("windows", "facts", "replay")
    )


def test_invalid_reducer_is_atomic_and_original_event_controls_output(env):
    broker, _ = env
    broker.publish("facts", [event()])
    broker.group("facts", "sum")
    receipt = broker.claim("facts", "sum", "w")[0]
    receipt["event"]["data"]["amount"] = "9999"
    assert broker.reduce_sum(receipt, amount="amount", keys=["currency"])["total"] == "0.10"
    broker.publish("facts", [event("two")])
    receipt = broker.claim("facts", "sum", "w")[0]
    with pytest.raises(ComponentError):
        broker.reduce_sum(receipt, amount="amount", keys=["currency"], width_seconds=20)
    assert broker.inspect()[0]["next_offset"] == 1
    broker.nack(receipt)


def test_captured_fact_adapter_and_integrity(env):
    broker, _ = env
    record = make_record(
        "synthetic",
        "row",
        "2026-01-01T00:00:00Z",
        "2026-01-02T00:00:00Z",
        {"amount": "0.10", "currency": "USD"},
        "a" * 64,
        "2026-01-03T00:00:00Z",
    )
    transformed = captured_event(record.model_dump())
    assert transformed["data"]["ingested_at"] == record.ingested_at
    broker.publish("facts", [transformed])
    broker.group("facts", "sum")
    receipt = broker.claim("facts", "sum", "w")[0]
    assert (
        broker.reduce_sum(receipt, amount="amount", keys=["currency"], data_field="payload")[
            "total"
        ]
        == "0.10"
    )
    with broker.db.transaction() as db:
        db.execute("UPDATE events SET digest=?", ("0" * 64,))
    broker.group("facts", "corrupt")
    with pytest.raises(ComponentError):
        broker.claim("facts", "corrupt", "w")


@pytest.mark.parametrize(
    "change",
    [
        {"source": "no-scheme"},
        {"id": "bad\nline"},
        {"time": "2026-01-01"},
        {"specversion": "0.1"},
        {"data": {"blob": "x" * 65536}},
    ],
)
def test_invalid_event_contract(change):
    value = event()
    value.update(change)
    with pytest.raises(ValueError):
        Event.model_validate(value)


def test_configuration_limits_latest_and_cli(env, tmp_path, monkeypatch, capsys):
    broker, _ = env
    with pytest.raises(ComponentError):
        broker.topic("../bad")
    with pytest.raises(ComponentError):
        broker.topic("facts", partitions=2)
    with pytest.raises(ComponentError):
        broker.group("missing", "reader")
    with pytest.raises(ComponentError):
        broker.publish("facts", [])
    broker.publish("facts", [event()])
    broker.group("facts", "tail", "latest")
    assert broker.claim("facts", "tail", "w") == []
    with pytest.raises(ComponentError):
        broker.group("facts", "tail")
    with pytest.raises(ComponentError):
        broker.inspect("sqlite_master")
    monkeypatch.setenv("EVENT_DATABASE", str(broker.db.path))
    p = tmp_path / "events.json"
    p.write_text(json.dumps([event("cli")]))
    for args in [
        ["publish", "--file", str(p)],
        ["group", "--group", "cli"],
        ["claim", "--group", "cli"],
        ["inspect", "--group", "cli"],
    ]:
        monkeypatch.setattr("sys.argv", ["real-time-event-processing", *args])
        main()
        assert capsys.readouterr().out
    p.write_text('[{"password":"never-print"}]')
    monkeypatch.setattr("sys.argv", ["real-time-event-processing", "publish", "--file", str(p)])
    with pytest.raises(SystemExit):
        main()
    assert "never-print" not in capsys.readouterr().err


def test_invalid_decimal_does_not_ack_or_write_aggregate(env):
    broker, _ = env
    broker.publish("facts", [event(amount="not-a-number")])
    broker.group("facts", "sum")
    receipt = broker.claim("facts", "sum", "worker")[0]
    with pytest.raises(ComponentError):
        broker.reduce_sum(receipt, amount="amount", keys=["currency"])
    assert broker.inspect()[0]["next_offset"] == 0 and broker.inspect("windows") == []
    broker.nack(receipt)
