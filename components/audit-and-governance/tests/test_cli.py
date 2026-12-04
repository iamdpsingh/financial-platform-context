import io
import json

import pytest
from conftest import event, source_row

from platform_audit.cli import MAX_INPUT, main, read_json
from platform_audit.ledger import Ledger


@pytest.fixture
def invoke(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("AUDIT_DATABASE", str(tmp_path / "cli.db"))
    monkeypatch.setenv("AUDIT_KEY_FILE", str(tmp_path / "cli.key"))

    def call(*args):
        monkeypatch.setattr("sys.argv", ["platform-audit", *args])
        main()
        return json.loads(capsys.readouterr().out)

    return call


def write(tmp_path, value, name="input.json"):
    p = tmp_path / name
    p.write_text(json.dumps(value))
    return str(p)


def test_cli_init_append_query_checkpoint_verify_and_lineage(invoke, tmp_path):
    assert invoke("init")["initialized"]
    events = [
        event("root", kind="research", outputs=[{"id": "raw", "version": "v1"}]),
        event(
            "derived",
            kind="lineage",
            inputs=[{"id": "raw", "version": "v1"}],
            outputs=[{"id": "clean", "version": "v1"}],
        ),
        event("decision", kind="decision", decision="approved", rationale="Synthetic decision"),
    ]
    assert (
        len(
            invoke("append", "--file", write(tmp_path, [e.model_dump(mode="json") for e in events]))
        )
        == 3
    )
    query = invoke(
        "query",
        "--kind",
        "decision",
        "--component-id",
        "76",
        "--actor",
        "researcher",
        "--resource",
        "dataset",
    )
    assert query[0]["event"]["decision"] == "approved"
    assert len(invoke("lineage", "--entity", "clean", "--version", "v1")["edges"]) == 1
    checkpoint = invoke("checkpoint")
    assert invoke("verify", "--checkpoint", write(tmp_path, checkpoint, "checkpoint.json"))[
        "checkpoint_verified"
    ]
    assert invoke("verify")["count"] == 3


def test_cli_import_and_single_append(invoke, tmp_path):
    invoke("init")
    assert (
        invoke("import-iam", "--file", write(tmp_path, [source_row()]), "--instance", "dev75")[
            "source_after"
        ]
        == 1
    )
    assert (
        invoke("append", "--file", write(tmp_path, event().model_dump(mode="json")))[0]["seq"] == 2
    )


def test_cli_standard_input(invoke, monkeypatch):
    invoke("init")
    monkeypatch.setattr(
        "sys.stdin", io.TextIOWrapper(io.BytesIO(event().model_dump_json().encode()))
    )
    assert invoke("append")[0]["seq"] == 1


def test_cli_validation_failure_redacts_raw_payload(invoke, tmp_path, capsys):
    invoke("init")
    payload = {"password": "synthetic-sensitive-marker"}
    with pytest.raises(SystemExit) as result:
        invoke("append", "--file", write(tmp_path, payload))
    assert result.value.code == 2
    output = capsys.readouterr()
    assert "synthetic-sensitive-marker" not in output.err + output.out
    assert "Invalid input" in output.err


def test_cli_integrity_failure_exits_nonzero_without_traceback(invoke, tmp_path, capsys):
    invoke("init")
    ledger = Ledger(tmp_path / "cli.db", tmp_path / "cli.key")
    ledger.append([event()])
    with ledger.transaction(write=True) as db:
        db.execute("UPDATE events SET record_hash=?", ("0" * 64,))
    with pytest.raises(SystemExit) as result:
        invoke("verify")
    assert result.value.code == 2
    output = capsys.readouterr().err
    assert "authentication failed" in output
    assert "Traceback" not in output


def test_cli_missing_storage_is_generic(invoke, capsys):
    with pytest.raises(SystemExit) as result:
        invoke("query")
    assert result.value.code == 2
    assert "private file" in capsys.readouterr().err


def test_bounded_input_reader(tmp_path):
    p = tmp_path / "big.json"
    p.write_bytes(b"x" * (MAX_INPUT + 1))
    with pytest.raises(ValueError, match="4 MiB"):
        read_json(str(p))
