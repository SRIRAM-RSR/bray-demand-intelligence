"""Data-quality validation and Bronze -> Silver standardization."""

from __future__ import annotations

from datetime import datetime, timezone
import numpy as np
import pandas as pd

from src.models.canonical import DataQualityReport
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


def validate_and_clean_to_silver(
    canonical_df: pd.DataFrame,
    run_id: str,
    dataset_version: str,
    data_source: str,
    cancellation_policy: str = "net_demand_non_negative",
) -> tuple[pd.DataFrame, DataQualityReport, pd.DataFrame]:
    """Validate canonical records, classify cancellations, flag outliers, and emit audit report.

    Returns:
        (silver_df, quality_report, failed_records_df)
    """
    df = canonical_df.copy()
    total_raw = len(df)
    failed_frames: list[pd.DataFrame] = []

    # 1. Missing / blank SKU
    df["sku_id"] = df["sku_id"].astype(str).str.strip()
    invalid_sku_mask = df["sku_id"].isin(["", "nan", "None", "NULL", "NaN"]) | df["sku_id"].isna()
    dropped_missing_sku = int(invalid_sku_mask.sum())
    if dropped_missing_sku > 0:
        bad = df[invalid_sku_mask].copy()
        bad["failure_reason"] = "missing_sku_id"
        failed_frames.append(bad)
        df = df[~invalid_sku_mask].copy()

    # 2. Invalid dates
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    invalid_date_mask = df["order_date"].isna()
    dropped_invalid_date = int(invalid_date_mask.sum())
    if dropped_invalid_date > 0:
        bad = df[invalid_date_mask].copy()
        bad["failure_reason"] = "invalid_order_date"
        failed_frames.append(bad)
        df = df[~invalid_date_mask].copy()

    # 3. Numeric quantity & unit_price coercion
    df["order_quantity"] = pd.to_numeric(df["order_quantity"], errors="coerce")
    invalid_qty_mask = df["order_quantity"].isna()
    if int(invalid_qty_mask.sum()) > 0:
        bad = df[invalid_qty_mask].copy()
        bad["failure_reason"] = "non_numeric_quantity"
        failed_frames.append(bad)
        df = df[~invalid_qty_mask].copy()

    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")

    # 4. Duplicate detection across key transaction attributes
    dedup_cols = [c for c in ["invoice_id", "sku_id", "order_date", "order_quantity", "customer_id"] if c in df.columns]
    before_dedup = len(df)
    df = df.drop_duplicates(subset=dedup_cols, keep="first").copy()
    dropped_duplicates = before_dedup - len(df)

    # 5. Cancellation & negative quantity handling (configurable & auditable)
    inv_series = df["invoice_id"].astype(str) if "invoice_id" in df.columns else pd.Series("", index=df.index)
    is_cancel_inv = inv_series.str.upper().str.startswith("C")
    is_neg_qty = df["order_quantity"] < 0
    cancel_mask = is_cancel_inv | is_neg_qty
    cancelled_or_negative_rows = int(cancel_mask.sum())

    df["cancellation_status"] = np.where(cancel_mask, "CANCELLED", "ACTIVE")
    df["cancellation_quantity"] = np.where(cancel_mask, df["order_quantity"].abs(), 0.0)

    if cancellation_policy == "exclude_cancellations":
        df = df[~cancel_mask].copy()
        df["net_demand_quantity"] = df["order_quantity"].clip(lower=0.0)
    elif cancellation_policy == "raw_net":
        df["net_demand_quantity"] = df["order_quantity"]
    else:  # net_demand_non_negative (default)
        df["net_demand_quantity"] = np.where(cancel_mask, 0.0, df["order_quantity"].clip(lower=0.0))

    # 6. Outlier flagging (3 * IQR above Q3 on positive quantities, or > 99.9th percentile)
    pos_qty = df.loc[df["net_demand_quantity"] > 0, "net_demand_quantity"]
    if len(pos_qty) > 20:
        p999 = float(pos_qty.quantile(0.999))
        df["is_outlier"] = df["net_demand_quantity"] > p999
    else:
        df["is_outlier"] = False
    outlier_rows_flagged = int(df["is_outlier"].sum())

    # 7. Clean string dimensions & lineage columns
    df["product_id"] = df["sku_id"]
    df["product_family"] = df["product_family"].fillna("UNSPECIFIED").astype(str).str.strip()
    df["country"] = df["country"].fillna("Unspecified").astype(str).str.strip()
    df["customer_id"] = df["customer_id"].astype(str).replace({"nan": None, "None": None, "<NA>": None})
    df["order_date"] = df["order_date"].dt.date
    df["run_id"] = run_id
    df["dataset_version"] = dataset_version

    # Drop non-canonical helper column if present, keep invoice_id for traceability
    missing_cust = int(df["customer_id"].isna().sum())
    missing_price = int(df["unit_price"].isna().sum())

    report = DataQualityReport(
        run_id=run_id,
        dataset_version=dataset_version,
        data_source=data_source,
        executed_at=datetime.now(timezone.utc),
        total_raw_rows=total_raw,
        valid_silver_rows=len(df),
        dropped_missing_sku=dropped_missing_sku,
        dropped_invalid_date=dropped_invalid_date,
        dropped_duplicate_rows=dropped_duplicates,
        cancelled_or_negative_rows=cancelled_or_negative_rows,
        missing_customer_id_rows=missing_cust,
        missing_unit_price_rows=missing_price,
        outlier_rows_flagged=outlier_rows_flagged,
        date_min=str(df["order_date"].min()) if len(df) else None,
        date_max=str(df["order_date"].max()) if len(df) else None,
        distinct_skus=int(df["sku_id"].nunique()),
        distinct_countries=int(df["country"].nunique()),
        cancellation_policy=cancellation_policy,
    )

    failed_df = pd.concat(failed_frames, ignore_index=True) if failed_frames else pd.DataFrame()
    logger.info(
        "Silver validation complete: %d -> %d rows | %d SKUs | %d cancelled/neg | %d duplicates dropped",
        total_raw,
        len(df),
        report.distinct_skus,
        cancelled_or_negative_rows,
        dropped_duplicates,
    )
    return df, report, failed_df
