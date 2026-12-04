"""Dedicated ERP Adapter for future Bray International ERP exports and custom uploads."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import pandas as pd

from src.config import load_column_mappings
from src.models.canonical import CANONICAL_COLUMNS
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class ERPAdapter:
    """Maps external CSV/Excel/Parquet exports into the Bray Canonical Data Model."""

    def __init__(self, source_name: str, column_mapping: dict[str, str] | None = None):
        self.source_name = source_name
        all_mappings = load_column_mappings()
        self.mapping = column_mapping or all_mappings.get(source_name, {})

    def load_file(self, file_path: Path) -> pd.DataFrame:
        suffix = file_path.suffix.lower()
        if suffix == ".csv":
            return pd.read_csv(file_path, low_memory=False)
        if suffix in {".xlsx", ".xls"}:
            sheets = pd.read_excel(file_path, sheet_name=None, engine="openpyxl")
            return pd.concat(sheets.values(), ignore_index=True)
        if suffix == ".parquet":
            return pd.read_parquet(file_path)
        raise ValueError(f"Unsupported file format: {suffix}")

    def map_to_canonical(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        """Apply configurable column mapping and populate canonical fields."""
        df = pd.DataFrame()
        for canonical_col in CANONICAL_COLUMNS:
            src_col = self.mapping.get(canonical_col, canonical_col)
            if src_col in raw_df.columns:
                df[canonical_col] = raw_df[src_col]
            else:
                df[canonical_col] = None

        # Preserve invoice_id if mapped for cancellation detection
        invoice_col = self.mapping.get("invoice_id")
        if invoice_col and invoice_col in raw_df.columns:
            df["invoice_id"] = raw_df[invoice_col].astype(str)
        elif "Invoice" in raw_df.columns:
            df["invoice_id"] = raw_df["Invoice"].astype(str)

        df["data_source"] = self.source_name
        # Derive product_id from sku_id if missing
        if df["product_id"].isna().all() and not df["sku_id"].isna().all():
            df["product_id"] = df["sku_id"]

        # Default metadata where absent in public benchmarks
        df["warehouse"] = df["warehouse"].fillna("DEFAULT")
        df["currency"] = df["currency"].fillna("GBP" if self.source_name == "uci_online_retail_ii" else "USD")

        # Preserve optional industrial Bray ERP fields if present
        optional_bray_cols = [
            "customer_country",
            "customer_sub_industry",
            "actual_shipment_date",
            "actual_shipped_quantity",
            "order_creation_date",
            "order_modification_date",
            "cancellation_date",
            "product_material",
            "pressure_class",
            "product_size",
            "valve_application",
            "distributor_end_user_flag",
            "supplier",
            "sourcing_country",
            "project_stage",
            "mro_vs_new_project",
        ]
        for col in optional_bray_cols:
            if col in raw_df.columns:
                df[col] = raw_df[col]
        return df

    @staticmethod
    def aggregate_demand(
        silver_df: pd.DataFrame,
        freq: str = "W",
        group_cols: list[str] | None = None,
    ) -> pd.DataFrame:
        """Aggregate cleaned Silver ERP records by SKU/customer/region at Weekly ('W') or Monthly ('M') frequency."""
        df = silver_df.copy()
        df["order_date"] = pd.to_datetime(df["order_date"])
        if freq == "M":
            df["period_start"] = df["order_date"].dt.to_period("M").dt.to_timestamp()
        else:
            df["period_start"] = df["order_date"].dt.to_period("W-SUN").apply(lambda p: p.start_time)

        dims = group_cols or ["sku_id"]
        return (
            df.groupby(dims + ["period_start"], as_index=False, dropna=False)
            .agg(
                net_demand_quantity=("net_demand_quantity", "sum"),
                order_quantity=("order_quantity", "sum"),
                order_lines=("order_quantity", "count"),
            )
            .sort_values(dims + ["period_start"])
            .reset_index(drop=True)
        )


def get_erp_integration_spec() -> dict[str, Any]:
    """Return expected Bray ERP fields and adapter contract for documentation/UI."""
    return {
        "required_fields": ["sku_id", "sales_order_date", "order_quantity"],
        "recommended_fields": [
            "product_family",
            "valve_type",
            "customer_id",
            "customer_industry",
            "requested_delivery_date",
            "confirmed_quantity",
            "warehouse",
            "region",
            "country",
            "project_id",
            "cancellation_status",
        ],
        "optional_industrial_fields": [
            "customer_country",
            "customer_sub_industry",
            "actual_shipment_date",
            "actual_shipped_quantity",
            "order_creation_date",
            "order_modification_date",
            "cancellation_date",
            "unit_price",
            "currency",
            "product_material",
            "pressure_class",
            "product_size",
            "valve_application",
            "distributor_end_user_flag",
            "supplier",
            "sourcing_country",
            "project_stage",
            "mro_vs_new_project",
        ],
        "supported_formats": ["CSV", "Excel (.xlsx/.xls)", "Parquet"],
        "notes": (
            "No Bray ERP credentials or live connection are configured. "
            "Place an export file in data/raw/ or upload via Page 9 with column mapping. "
            "Optional industrial fields are preserved when present and never assumed."
        ),
    }
