import json

import pytest
from test_contract import fact

from platform_lakehouse.cli import main
from platform_lakehouse.common import ComponentError
from platform_lakehouse.lake import Lakehouse


@pytest.fixture
def lake(tmp_path):
    return Lakehouse(tmp_path / "lake")


def test_native_parquet_snapshots_duplicate_retries_and_compaction(lake):
    assert lake.commit("facts", [fact(source_id="one")]) == {"version": 1, "inserted": 1, "rows": 1}
    assert lake.commit("facts", [fact(source_id="two")])["version"] == 2
    assert lake.commit("facts", [fact(source_id="two")])["inserted"] == 0
    assert len(lake.query("facts", version=1)) == 1
    assert len(lake.query("facts")) == 2
    assert lake.query("facts", source="missing") == []
    before = lake.query("facts")
    assert lake.compact("facts")["rows"] == 2
    assert lake.query("facts") == before
    assert len(lake.snapshots("facts")) == 3
    files = list((lake.root / "data").rglob("*.parquet"))
    assert files and files[0].read_bytes()[:4] == b"PAR1"
    assert lake.orphans() == []
    assert Lakehouse(lake.root).query("facts") == before


def test_additive_payload_schema_and_breaking_type_rejection(lake):
    lake.commit("facts", [fact(source_id="one")])
    lake.commit("facts", [fact(source_id="two", extra={"sector": "banking"})])
    assert lake.snapshots("facts")[-1]["payload_schema"]["sector"] == "string"
    with pytest.raises(ComponentError):
        lake.commit("facts", [fact(source_id="three", extra={"amount": 1})])
    assert len(lake.query("facts")) == 2
    with pytest.raises(ComponentError):
        lake.commit(
            "batch",
            [
                fact(source_id="a", extra={"count": 1}),
                fact(source_id="b", extra={"count": "wrong-type"}),
            ],
        )


def test_file_and_manifest_corruption_fail_closed(lake):
    lake.commit("facts", [fact()])
    manifest = lake.snapshots("facts")[0]
    path = lake.root / manifest["files"][0]["path"]
    path.write_bytes(b"corrupt")
    for operation in [
        lambda: lake.query("facts"),
        lambda: lake.commit("facts", [fact(source_id="new")]),
    ]:
        with pytest.raises(ComponentError):
            operation()


def test_catalog_digest_detection(lake):
    lake.commit("facts", [fact()])
    with lake.db.transaction() as db:
        db.execute("UPDATE snapshots SET digest=?", ("0" * 64,))
    with pytest.raises(ComponentError):
        lake.query("facts")


def test_interrupted_publication_leaves_only_unreferenced_objects(lake, monkeypatch):
    lake.commit("facts", [fact(source_id="one")])
    original = lake._file

    def crash(*args):
        original(*args)
        raise RuntimeError("simulated before manifest commit")

    monkeypatch.setattr(lake, "_file", crash)
    with pytest.raises(RuntimeError):
        lake.commit("facts", [fact(source_id="two")])
    assert len(lake.query("facts")) == 1 and len(lake.orphans()) == 1
    assert len(lake.snapshots("facts")) == 1


@pytest.mark.parametrize(
    "call",
    [
        lambda lake: lake.commit("../escape", [fact()]),
        lambda lake: lake.commit("facts", []),
        lambda lake: lake.query("missing"),
        lambda lake: lake.query("facts", limit=0),
        lambda lake: lake.compact("missing"),
    ],
)
def test_invalid_operations(lake, call):
    with pytest.raises(ComponentError):
        call(lake)


def test_first_capture_metadata_survives_duplicate_fact(lake):
    first = fact(ingested="2026-01-03T00:00:00Z")
    later = fact(ingested="2026-02-01T00:00:00Z")
    lake.commit("facts", [first, later])
    assert lake.query("facts")[0]["ingested_at"] == first["ingested_at"]


def test_cli_all_commands_and_redaction(lake, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LAKEHOUSE_ROOT", str(lake.root))
    p = tmp_path / "records.json"
    p.write_text(json.dumps([fact()]))
    for args in [["append", "--file", str(p)], ["query"], ["snapshots"], ["compact"], ["orphans"]]:
        monkeypatch.setattr("sys.argv", ["financial-data-lakehouse", *args])
        main()
        assert capsys.readouterr().out
    p.write_text('[{"password":"never-print"}]')
    monkeypatch.setattr("sys.argv", ["financial-data-lakehouse", "append", "--file", str(p)])
    with pytest.raises(SystemExit):
        main()
    assert "never-print" not in capsys.readouterr().err
