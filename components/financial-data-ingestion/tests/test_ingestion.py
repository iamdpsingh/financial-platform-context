import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from platform_ingestion.cli import main
from platform_ingestion.common import ComponentError
from platform_ingestion.ingest import Ingestor, Source


@pytest.fixture
def store(tmp_path):
    return Ingestor(tmp_path / "capture", clock=lambda: "2026-01-03T00:00:00Z")


def raw(i=1, amount="0.10"):
    return json.dumps(
        {
            "id": str(i),
            "amount": amount,
            "event_time": "2026-01-01T00:00:00Z",
            "available_at": "2026-01-02T00:00:00Z",
        }
    )


def test_checkpoint_resume_duplicate_retry_and_revision(store):
    data = ("\n".join([raw(1), raw(2), raw(3)])).encode()
    first = store.ingest({"name": "prices"}, data, batch_size=1, max_batches=1)
    assert first["cursor"] == 1 and not first["complete"]
    restarted = Ingestor(store.root, clock=lambda: "2026-01-04T00:00:00Z")
    rest = restarted.ingest({"name": "prices"}, data, batch_size=1)
    assert rest["inserted"] == 2 and rest["complete"]
    assert restarted.ingest({"name": "prices"}, data)["processed"] == 0
    assert len(restarted.records()) == 3
    revised = restarted.ingest({"name": "prices"}, raw(1, "0.20").encode())
    assert revised["inserted"] == 1 and len(restarted.records()) == 4
    assert store.records()[0]["source_version"]


def test_quarantine_decimal_precision_and_duplicate_json_fields(store):
    data = (raw() + "\nnot-json\n" + raw(2) + '\n{"id":"first","id":"second"}').encode()
    report = store.ingest({"name": "prices"}, data)
    assert report["inserted"] == 2 and report["quarantined"] == 2
    assert [r["line"] for r in store.quarantine()] == [2, 4]
    numeric = b'{"id":"decimal","amount":0.1000000000000000001,"event_time":"2026-01-01T00:00:00Z","available_at":"2026-01-02T00:00:00Z"}'
    store.ingest({"name": "prices"}, numeric)
    assert (
        next(r for r in store.records() if r["source_record_id"] == "decimal")["payload"]["amount"]
        == "0.1000000000000000001"
    )
    assert "not-json" not in json.dumps(store.quarantine())


def test_csv_text_and_bad_rows(store):
    csv = b"id,amount,event_time,available_at\n1,10,2026-01-01T00:00:00Z,2026-01-02T00:00:00Z\n2,missing\n"
    result = store.ingest({"name": "csv", "format": "csv"}, csv)
    assert result["inserted"] == 1 and result["quarantined"] == 1
    text = store.ingest(
        {
            "name": "document",
            "format": "text",
            "event_time": "2026-01-01T00:00:00Z",
            "available_at": "2026-01-02T00:00:00Z",
        },
        b"Synthetic central bank statement",
    )
    assert text["inserted"] == 1
    assert any("text" in r["payload"] for r in store.records())
    with pytest.raises(ComponentError):
        store.ingest({"name": "bad", "format": "csv"}, b"id,id\n1,2")
    with pytest.raises(ValueError):
        Source(name="doc", format="text")
    with pytest.raises(ValueError):
        Source(name="bad", format="binary")


def test_raw_evidence_integrity_and_bounds(store):
    data = raw().encode()
    version = store.blob(data)
    (store.root / "raw" / version).write_bytes(b"corrupt")
    with pytest.raises(ComponentError):
        store.ingest({"name": "prices"}, data)
    for kwargs in [{"batch_size": 0}, {"max_batches": 0}]:
        with pytest.raises(ComponentError):
            store.ingest({"name": "prices"}, b"", **kwargs)
    with pytest.raises(ComponentError):
        store.ingest({"name": "prices"}, b"x" * (10 * 1024 * 1024 + 1))


def test_real_http_retries_conditional_cache_and_redirect_rejection(store):
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            calls.append(dict(self.headers))
            if self.path == "/redirect":
                self.send_response(302)
                self.send_header("Location", "http://example.com/")
                self.end_headers()
                return
            if len(calls) == 1:
                self.send_response(503)
                self.send_header("Retry-After", "0")
                self.end_headers()
                return
            if self.headers.get("If-None-Match") == '"v1"':
                self.send_response(304)
                self.end_headers()
                return
            body = raw().encode()
            self.send_response(200)
            self.send_header("ETag", '"v1"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    th = threading.Thread(target=http.serve_forever, daemon=True)
    th.start()
    waits = []
    try:
        url = f"http://127.0.0.1:{http.server_port}/data"
        first = store.fetch(url, sleep=waits.append)
        assert waits == [0] and first == store.fetch(url)
        assert calls[-1].get("If-None-Match") == '"v1"'
        with pytest.raises(ComponentError):
            store.fetch(f"http://127.0.0.1:{http.server_port}/redirect")
    finally:
        http.shutdown()
        http.server_close()
        th.join()


@pytest.mark.parametrize(
    "url",
    [
        "file:///tmp/x",
        "http://example.com/a",
        "https://user:password@example.com/a",
        "https://example.com/?token=x",
    ],
)
def test_no_credential_or_unsafe_source_requests(store, url):
    with pytest.raises(ComponentError):
        store.fetch(url)


def test_cli_ingest_export_and_redacted_failure(store, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("INGESTION_ROOT", str(store.root))
    p = tmp_path / "data.jsonl"
    p.write_text(raw())
    config = tmp_path / "source.json"
    config.write_text('{"name":"prices"}')
    for args in [
        ["ingest", "--file", str(p), "--config", str(config)],
        ["records"],
        ["quarantine"],
    ]:
        monkeypatch.setattr("sys.argv", ["financial-data-ingestion", *args])
        main()
        assert capsys.readouterr().out
    config.write_text('{"name":"../never-print-sensitive"}')
    monkeypatch.setattr(
        "sys.argv",
        ["financial-data-ingestion", "ingest", "--file", str(p), "--config", str(config)],
    )
    with pytest.raises(SystemExit):
        main()
    assert "never-print-sensitive" not in capsys.readouterr().err


def test_raw_capture_failure_never_publishes_partial_hash_object(store, monkeypatch):
    import os

    from platform_ingestion.common import sha

    data = b"synthetic interrupted raw source"
    version = sha(data)
    original = os.fsync

    def fail(_):
        raise OSError("synthetic storage failure")

    monkeypatch.setattr(os, "fsync", fail)
    with pytest.raises(OSError):
        store.blob(data)
    assert not (store.root / "raw" / version).exists()
    monkeypatch.setattr(os, "fsync", original)
    assert store.blob(data) == version
    assert (store.root / "raw" / version).read_bytes() == data


def test_record_count_cap_and_deep_source_json_are_bounded(store):
    with pytest.raises(ComponentError):
        store.ingest({"name": "prices"}, b"{}\n" * 50_001)
    nested = ("[" * 1100 + "0" + "]" * 1100).encode()
    result = store.ingest({"name": "prices"}, nested)
    assert result["quarantined"] == 1 and result["inserted"] == 0
