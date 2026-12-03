"""DuckDB + Parquet Lakehouse Storage Layer (BRONZE -> SILVER -> GOLD -> FEATURE -> FORECAST -> EVENTS)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from src.config import PathsConfig
from src.models.canonical import DataQualityReport
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class LakehouseStorage:
    """Manages versioned Parquet layers and DuckDB analytical views/tables."""

    def __init__(self, paths: PathsConfig):
        self.paths = paths
        self.paths.ensure_dirs()
        self.db_path = paths.duckdb_path

    def connect(self) -> duckdb.DuckDBPyConnection:
        return duckdb.connect(str(self.db_path))

    def write_parquet(self, df: pd.DataFrame, layer: str, name: str) -> Path:
        layer_dir = getattr(self.paths, f"{layer}_dir")
        layer_dir.mkdir(parents=True, exist_ok=True)
        out_path = layer_dir / f"{name}.parquet"
        df.to_parquet(out_path, index=False)
        logger.info("Wrote %s/%s.parquet (%d rows)", layer, name, len(df))
        return out_path

    def read_parquet(self, layer: str, name: str) -> pd.DataFrame:
        path = getattr(self.paths, f"{layer}_dir") / f"{name}.parquet"
        if not path.exists():
            raise FileNotFoundError(f"Parquet artifact not found: {path}")
        return pd.read_parquet(path)

    def register_parquet_table(self, table_name: str, parquet_path: Path) -> None:
        con = self.connect()
        try:
            p_str = str(parquet_path).replace("\\", "/")
            con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM read_parquet('{p_str}')")
        finally:
            con.close()

    def query(self, sql: str) -> pd.DataFrame:
        con = self.connect()
        try:
            return con.execute(sql).df()
        finally:
            con.close()

    def log_pipeline_run(
        self,
        run_id: str,
        stage: str,
        status: str,
        dataset_version: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        con = self.connect()
        try:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS pipeline_runs (
                    run_id VARCHAR,
                    stage VARCHAR,
                    status VARCHAR,
                    dataset_version VARCHAR,
                    executed_at TIMESTAMP,
                    details_json VARCHAR
                )
                """
            )
            con.execute(
                "INSERT INTO pipeline_runs VALUES (?, ?, ?, ?, ?, ?)",
                [
                    run_id,
                    stage,
                    status,
                    dataset_version,
                    datetime.now(timezone.utc),
                    json.dumps(details or {}),
                ],
            )
        finally:
            con.close()

    def save_quality_report(self, report: DataQualityReport) -> Path:
        out_path = self.paths.reports_dir / "data_quality_report.json"
        out_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
        return out_path

    def build_gold_weekly_demand(self, silver_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Aggregate Silver transactions into dense weekly SKU demand (GOLD) and SKU metadata using DuckDB."""
        logger.info("Building Gold weekly demand & SKU metadata via DuckDB...")
        con = duckdb.connect()
        try:
            con.register("silver", silver_df)

            sku_meta = con.execute(
                """
                SELECT
                    sku_id,
                    COALESCE(MODE(product_family), 'UNSPECIFIED') AS product_family,
                    COALESCE(MODE(country), 'Unspecified') AS primary_country,
                    MEDIAN(unit_price) AS median_unit_price,
                    COUNT(*) AS total_orders,
                    COUNT(DISTINCT customer_id) AS distinct_customers,
                    COUNT(DISTINCT country) AS distinct_countries,
                    MIN(CAST(order_date AS DATE)) AS first_date,
                    MAX(CAST(order_date AS DATE)) AS last_date
                FROM silver
                GROUP BY sku_id
                """
            ).df()

            weekly_sparse = con.execute(
                """
                SELECT
                    sku_id,
                    DATE_TRUNC('week', CAST(order_date AS TIMESTAMP)) AS week_start,
                    SUM(net_demand_quantity) AS demand,
                    SUM(CASE WHEN order_quantity > 0 THEN order_quantity ELSE 0.0 END) AS gross_demand,
                    SUM(COALESCE(cancellation_quantity, 0.0)) AS cancelled_qty,
                    COUNT(*) AS order_count,
                    AVG(unit_price) AS avg_unit_price
                FROM silver
                GROUP BY sku_id, DATE_TRUNC('week', CAST(order_date AS TIMESTAMP))
                """
            ).df()

            global_min_week = pd.to_datetime(weekly_sparse["week_start"].min())
            global_max_week = pd.to_datetime(weekly_sparse["week_start"].max())
            all_weeks = pd.date_range(global_min_week, global_max_week, freq="W-MON")

            first_weeks = weekly_sparse.groupby("sku_id", as_index=False)["week_start"].min().rename(
                columns={"week_start": "sku_first_week"}
            )
            weeks_df = pd.DataFrame({"week_start": all_weeks})
            con.register("weekly_sparse", weekly_sparse)
            con.register("weeks_df", weeks_df)
            con.register("first_weeks", first_weeks)

            dense_df = con.execute(
                """
                SELECT
                    f.sku_id,
                    w.week_start,
                    COALESCE(s.demand, 0.0) AS demand,
                    COALESCE(s.gross_demand, 0.0) AS gross_demand,
                    COALESCE(s.cancelled_qty, 0.0) AS cancelled_qty,
                    COALESCE(s.order_count, 0) AS order_count,
                    s.avg_unit_price,
                    CASE WHEN s.demand IS NULL THEN 1 ELSE 0 END AS is_zero_filled
                FROM first_weeks f
                CROSS JOIN weeks_df w
                LEFT JOIN weekly_sparse s
                    ON f.sku_id = s.sku_id AND w.week_start = s.week_start
                WHERE w.week_start >= f.sku_first_week
                ORDER BY f.sku_id, w.week_start
                """
            ).df()

            country_weekly = con.execute(
                """
                SELECT
                    country,
                    DATE_TRUNC('week', CAST(order_date AS TIMESTAMP)) AS week_start,
                    SUM(net_demand_quantity) AS demand,
                    COUNT(*) AS order_count,
                    COUNT(DISTINCT sku_id) AS active_skus
                FROM silver
                GROUP BY country, DATE_TRUNC('week', CAST(order_date AS TIMESTAMP))
                ORDER BY country, week_start
                """
            ).df()
        finally:
            con.close()

        gold_weekly_path = self.write_parquet(dense_df, "gold", "weekly_sku_demand")
        gold_meta_path = self.write_parquet(sku_meta, "gold", "sku_metadata")
        self.register_parquet_table("gold_weekly_sku_demand", gold_weekly_path)
        self.register_parquet_table("gold_sku_metadata", gold_meta_path)

        cw_path = self.write_parquet(country_weekly, "gold", "weekly_country_demand")
        self.register_parquet_table("gold_weekly_country_demand", cw_path)

        return dense_df, sku_meta
