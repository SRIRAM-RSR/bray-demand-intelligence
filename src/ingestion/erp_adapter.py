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
        return df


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
        "supported_formats": ["CSV", "Excel (.xlsx/.xls)", "Parquet"],
        "notes": (
            "No Bray ERP credentials or live connection are configured. "
            "Place an export file in data/raw/ or upload via Page 9 with column mapping."
        ),
    }
