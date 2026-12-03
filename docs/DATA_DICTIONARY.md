# Canonical Data Dictionary

All downstream demand analysis, forecasting, and UI modules operate strictly on the Canonical Data Model (`src/models/canonical.py`).

| Column | Type | Required | Description |
|---|---|---|---|
| `sku_id` | string | Yes | Unique stock keeping unit identifier |
| `product_id` | string | Yes | Product identifier (defaults to `sku_id` if absent) |
| `product_family` | string | No | Valve family / product category description |
| `valve_type` | string | No | Specific Bray valve type / series |
| `customer_id` | string | No | Customer account identifier |
| `customer_industry` | string | No | End-market industry (e.g., Oil & Gas, Chemical, Water) |
| `order_date` | date | Yes | Sales order / invoice date |
| `requested_delivery_date` | date | No | Customer requested delivery date |
| `actual_delivery_date` | date | No | Actual shipment/delivery date |
| `order_quantity` | float | Yes | Raw ordered quantity |
| `confirmed_quantity` | float | No | Confirmed order quantity |
| `cancellation_quantity` | float | No | Cancelled quantity (`abs(order_quantity)` if cancelled) |
| `net_demand_quantity` | float | Yes | Standardized net demand after configurable cancellation policy |
| `warehouse` | string | No | Fulfilling warehouse / plant code |
| `region` | string | No | Sales region |
| `country` | string | No | Customer/order country |
| `project_id` | string | No | Capital project / EPC project identifier |
| `currency` | string | No | Transaction currency |
| `unit_price` | float | No | Unit selling price |
| `cancellation_status` | enum | Yes | `ACTIVE`, `CANCELLED`, `RETURN`, or `CORRECTION` |
| `data_source` | string | Yes | Source system or benchmark dataset identifier |
