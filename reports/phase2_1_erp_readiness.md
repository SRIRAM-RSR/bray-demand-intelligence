# Phase 2.1 Bray ERP Readiness Audit

**Audited Modules:** `src/ingestion/erp_adapter.py`, `src/validation/quality.py`, `configs/column_mappings.yaml`

## Contract Verification
- **Required Fields:** `sku_id`, `sales_order_date`, `order_quantity`
- **Recommended Fields:** `product_family`, `valve_type`, `customer_id`, `customer_industry`, `requested_delivery_date`, `confirmed_quantity`, `warehouse`, `region`, `project_id`, `cancellation_status`
- **Optional Industrial Fields Preserved:** `customer_country`, `customer_sub_industry`, `actual_shipment_date`, `actual_shipped_quantity`, `order_creation_date`, `order_modification_date`, `cancellation_date`, `product_material`, `pressure_class`, `product_size`, `valve_application`, `distributor_end_user_flag`, `supplier`, `sourcing_country`, `project_stage`, `mro_vs_new_project`.

## Hardening & Tested Scenarios (`tests/test_phase2_1_hardening.py`)
1. **Duplicate & Cancelled Order Lines:** Deduplicated on transaction keys and audited via `cancellation_status` & `cancellation_quantity`.
2. **Missing Optional Fields:** Defaults applied cleanly without raising exceptions.
3. **Weekly & Monthly / Customer & Regional Aggregation:** Added `ERPAdapter.aggregate_demand(silver_df, freq="W"|"M", group_cols=...)` and verified both weekly regional and monthly customer aggregations.
4. **Backward Compatibility:** `uci_online_retail_ii` mapping and Phase 1 Silver/Gold contracts remain 100% intact.
5. **Status:** No live Bray ERP data is present; all ERP tests use synthetic schema fixtures.
