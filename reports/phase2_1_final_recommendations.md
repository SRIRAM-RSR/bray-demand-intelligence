# Phase 2.1 Final Recommendations & Readiness Sign-Off

## Verified Readiness
- **Phase 1 Forecasting Benchmark:** Preserved (`Chronos-2 WAPE 62.45%` vs `MovingAverage 68.76%`, `+9.18%` relative improvement across 4,229 backtested SKUs).
- **Phase 2 Causal & Proxy Architecture:** Verified, hardened, and reproducible via `python scripts/run_phase2.py`.
- **Automated Test Suite:** Expanded and passing (`tests/test_phase2_1_hardening.py` + all Phase 1 & Phase 2 tests).

## Remaining Limitations (Cannot Be Resolved Without Bray ERP Data)
1. **No Bray SKU/Valve-Family Sales Data:** Public FRED & UN Comtrade HS 8481 proxies cannot validate Bray's SKU-level, valve-family (`Gate`, `Ball`, `Butterfly`, `Control`, `Safety`, `Check`), or MRO-vs-Project demand elasticities.
2. **Small Cluster Count in Annual Comtrade (`n=4`):** Insufficient for causal DiD or Synthetic Control.

## Recommended Next Actions
1. **Provision Historical Bray ERP Export** (minimum 24–36 months of order lines with `sku_id`, `product_family`, `valve_type`, `customer_industry`, `sales_order_date`, `order_quantity`, `confirmed_quantity`, `cancellation_status`, and ideally `mro_vs_new_project` and `project_id`).
2. **Run `ERPAdapter("bray_erp_default")` + Silver/Gold Pipeline** on Bray data to establish Bray's internal Chronos-2 baseline.
3. **Re-run Pilots 1–3 on Bray Customer-Industry × Valve-Family Panels** before promoting any external macro/event variable into Chronos-2 covariates.
