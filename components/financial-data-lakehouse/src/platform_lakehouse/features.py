"""Polars + PyArrow feature store and safe analytical SQL over verified Lakehouse Parquet snapshots."""

import json
import re
from contextlib import closing
from pathlib import Path

import duckdb
import polars as pl

from .common import ComponentError, sha
from .lake import Lakehouse

UNSAFE_SQL_RE = re.compile(
    r"(;|--|/\*|\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|COPY|PRAGMA|CALL)\b)",
    re.IGNORECASE,
)


def _verified_parquet_paths(
    lakehouse: Lakehouse, dataset: str, version: int | None = None
) -> tuple[int, list[Path]]:
    with lakehouse.db.transaction() as db:
        manifest = lakehouse._manifest(db, dataset, version)
    paths = [lakehouse.root / info["path"] for info in manifest["files"]]
    return manifest["version"], paths


def load_snapshot_frame(
    lakehouse: Lakehouse, dataset: str, *, version: int | None = None
) -> pl.DataFrame:
    """Load a SHA-256-verified snapshot's Parquet objects into a sorted Polars DataFrame."""
    _, paths = _verified_parquet_paths(lakehouse, dataset, version)
    if not paths:
        return pl.DataFrame()
    df = pl.read_parquet([str(p) for p in paths])
    if "payload" in df.columns:
        parsed_rows = [json.loads(item) for item in df["payload"].to_list()]
        payload_df = pl.DataFrame(parsed_rows)
        overlap = set(df.columns) & set(payload_df.columns)
        if overlap:
            payload_df = payload_df.rename({c: f"payload_{c}" for c in overlap})
        df = pl.concat([df.drop("payload"), payload_df], how="horizontal_extend")
    sort_cols = [c for c in ("event_time", "available_at", "record_id") if c in df.columns]
    return df.sort(sort_cols) if sort_cols else df


def build_feature_store(
    lakehouse: Lakehouse,
    dataset: str,
    *,
    symbol_field: str = "symbol",
    value_field: str = "close",
    windows: tuple[int, ...] = (5, 20),
    version: int | None = None,
    persist_name: str | None = None,
) -> dict:
    """Compute causal per-symbol rolling returns, means, stds, and z-scores without lookahead."""
    if not windows or any(w < 2 or w > 252 for w in windows):
        raise ComponentError("Feature windows must be integers in [2, 252]")
    snap_version, _ = _verified_parquet_paths(lakehouse, dataset, version)
    df = load_snapshot_frame(lakehouse, dataset, version=snap_version)
    if df.is_empty():
        raise ComponentError("Cannot build features from empty snapshot")
    if symbol_field not in df.columns or value_field not in df.columns:
        raise ComponentError(f"Required fields '{symbol_field}' and '{value_field}' missing")

    work = df.with_columns(
        pl.col(symbol_field).cast(pl.String).alias("_sym"),
        pl.col(value_field).cast(pl.Float64).alias("_val"),
    ).sort(["_sym", "event_time", "available_at", "record_id"])
    exprs = [
        ((pl.col("_val") / pl.col("_val").shift(1).over("_sym")) - 1.0).alias("return_1"),
    ]
    for w in windows:
        mean_col = f"rolling_mean_{w}"
        std_col = f"rolling_std_{w}"
        exprs.extend(
            [
                pl.col("_val")
                .rolling_mean(window_size=w, min_samples=w)
                .over("_sym")
                .alias(mean_col),
                pl.col("_val")
                .rolling_std(window_size=w, min_samples=w)
                .over("_sym")
                .alias(std_col),
            ]
        )
    enriched = work.with_columns(exprs)
    z_exprs = []
    for w in windows:
        mean_col = f"rolling_mean_{w}"
        std_col = f"rolling_std_{w}"
        z_exprs.append(
            pl.when(pl.col(std_col) > 0.0)
            .then((pl.col("_val") - pl.col(mean_col)) / pl.col(std_col))
            .otherwise(None)
            .alias(f"zscore_{w}")
        )
    enriched = enriched.with_columns(z_exprs).drop(["_sym", "_val"])

    feature_artifact = None
    if persist_name is not None:
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", persist_name):
            raise ComponentError("Invalid feature store artifact name")
        feat_dir = lakehouse.root / "features"
        feat_dir.mkdir(mode=0o700, exist_ok=True)
        out_path = feat_dir / f"{persist_name}.parquet"
        enriched.write_parquet(out_path, compression="zstd")
        out_path.chmod(0o600)
        digest = sha(out_path.read_bytes())
        feature_artifact = {"path": str(out_path.relative_to(lakehouse.root)), "sha256": digest}

    rows = [
        {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in row.items()}
        for row in enriched.drop("envelope", strict=False).to_dicts()
    ]
    return {
        "dataset": dataset,
        "snapshot_version": snap_version,
        "row_count": len(rows),
        "windows": list(windows),
        "artifact": feature_artifact,
        "rows": rows,
    }


def run_read_only_sql(
    lakehouse: Lakehouse,
    dataset: str,
    *,
    where_clause: str | None = None,
    version: int | None = None,
    limit: int = 1000,
) -> list[dict]:
    """Run a bounded read-only DuckDB analytical query over verified Parquet snapshots."""
    if not 1 <= limit <= 10_000:
        raise ComponentError("Invalid SQL limit")
    if where_clause is not None and UNSAFE_SQL_RE.search(where_clause):
        raise ComponentError("Unsafe SQL expression rejected")
    _, paths = _verified_parquet_paths(lakehouse, dataset, version)
    if not paths:
        return []
    file_list = [str(p) for p in paths]
    where_sql = f" WHERE {where_clause}" if where_clause else ""
    query = f"SELECT record_id, source, source_record_id, CAST(event_time AS VARCHAR) AS event_time, CAST(available_at AS VARCHAR) AS available_at, payload FROM read_parquet(?){where_sql} ORDER BY event_time, record_id LIMIT ?"  # noqa: S608 — bounded read-only predicate validated above
    with closing(duckdb.connect(config={"threads": 2, "memory_limit": "256MB"})) as db:
        cur = db.execute(query, [file_list, limit])
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]
