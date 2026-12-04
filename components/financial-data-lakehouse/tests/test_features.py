"""Tests for Polars/PyArrow feature store and read-only DuckDB analytical SQL."""

import json
import subprocess
import sys

import pytest

from platform_lakehouse.common import ComponentError, sha
from platform_lakehouse.contract import make_record
from platform_lakehouse.features import build_feature_store, load_snapshot_frame, run_read_only_sql
from platform_lakehouse.lake import Lakehouse


def _sample_records():
    rows = []
    for day, price in [("01", "100.0"), ("02", "102.0"), ("03", "104.0"), ("04", "106.0")]:
        rows.append(
            make_record(
                "equities",
                f"AAPL:{day}",
                f"2026-12-{day}T00:00:00Z",
                f"2026-12-{day}T21:00:00Z",
                {"symbol": "AAPL", "close": price},
                sha(b"raw"),
                f"2026-12-{day}T21:05:00Z",
            ).model_dump()
        )
    return rows


def test_polars_feature_store_and_causal_rolling(tmp_path):
    lake = Lakehouse(tmp_path / "lake")
    lake.commit("prices", _sample_records())

    frame = load_snapshot_frame(lake, "prices")
    assert frame.height == 4
    assert "symbol" in frame.columns and "close" in frame.columns

    res = build_feature_store(
        lake,
        "prices",
        symbol_field="symbol",
        value_field="close",
        windows=(2,),
        persist_name="aapl_feats",
    )
    assert res["row_count"] == 4
    assert res["artifact"] is not None
    assert (tmp_path / "lake" / res["artifact"]["path"]).exists()
    rows = res["rows"]
    # First row has no prior close -> return_1 is None, rolling_mean_2 is None
    assert rows[0]["return_1"] is None
    assert rows[0]["rolling_mean_2"] is None
    # Second row: (102/100)-1 = 0.02, rolling_mean_2 = 101.0
    assert abs(rows[1]["return_1"] - 0.02) < 1e-9
    assert abs(rows[1]["rolling_mean_2"] - 101.0) < 1e-9
    assert rows[1]["zscore_2"] is not None


def test_read_only_sql_and_error_guards(tmp_path):
    lake = Lakehouse(tmp_path / "lake")
    lake.commit("prices", _sample_records())

    rows = run_read_only_sql(lake, "prices", where_clause="source = 'equities'", limit=2)
    assert len(rows) == 2

    with pytest.raises(ComponentError):
        run_read_only_sql(lake, "prices", where_clause="1=1; DROP TABLE snapshots")
    with pytest.raises(ComponentError):
        build_feature_store(lake, "prices", windows=(1,))
    with pytest.raises(ComponentError):
        build_feature_store(lake, "prices", symbol_field="missing", windows=(2,))
    with pytest.raises(ComponentError):
        build_feature_store(lake, "prices", windows=(2,), persist_name="Bad Name!")


def test_lakehouse_features_and_sql_cli(tmp_path):
    lake_root = tmp_path / "cli_lake"
    lake = Lakehouse(lake_root)
    lake.commit("prices", _sample_records())

    cfg = tmp_path / "feat_cfg.json"
    cfg.write_text(json.dumps({"symbol_field": "symbol", "value_field": "close", "windows": [2]}))
    env = {"LAKEHOUSE_ROOT": str(lake_root)}
    feat_out = subprocess.run(  # noqa: S603 — fixed Python module CLI test
        [
            sys.executable,
            "-m",
            "platform_lakehouse.cli",
            "features",
            "--dataset",
            "prices",
            "--file",
            str(cfg),
        ],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(feat_out.stdout)["row_count"] == 4

    sql_out = subprocess.run(  # noqa: S603 — fixed Python module CLI test
        [
            sys.executable,
            "-m",
            "platform_lakehouse.cli",
            "sql",
            "--dataset",
            "prices",
            "--limit",
            "3",
        ],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert len(json.loads(sql_out.stdout)) == 3
