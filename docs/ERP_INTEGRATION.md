# Bray International ERP Integration Guide

The platform is designed so that the public benchmark dataset (`uci_online_retail_ii`) can be replaced with Bray's production ERP exports (SAP, Oracle, Infor, or custom SQL exports) **without modifying any forecasting, event intelligence, or dashboard code**.

## Step 1: Export Required & Recommended Fields
Export historical sales order lines in CSV, Excel (`.xlsx`), or Parquet with the following schema (or map your existing column names in `configs/column_mappings.yaml`):

- **Required:** `sku_id`, `sales_order_date`, `order_quantity`
- **Recommended:** `product_family`, `valve_type`, `customer_id`, `customer_industry`, `requested_delivery_date`, `confirmed_quantity`, `warehouse`, `region`, `country`, `project_id`, `cancellation_status`

## Step 2: Configure Column Mapping
Update `bray_erp_default` in `configs/column_mappings.yaml` to map your ERP column names to the canonical fields.

## Step 3: Load via ERPAdapter or Page 9 UI
- **Batch CLI:** Use `ERPAdapter("bray_erp_default").load_file(path)` and pass to `validate_and_clean_to_silver(...)`.
- **Interactive UI:** Open **Page 9 — Data & Pipeline Operations** and upload the CSV/Excel export directly.

> **Note:** No live Bray ERP credentials or direct database connectors are embedded in this repository. All integration is file/API-contract driven until authorized ERP access is provisioned.
