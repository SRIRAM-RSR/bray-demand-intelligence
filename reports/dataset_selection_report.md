# Dataset Discovery and Selection Report

## Executive Summary
**Selected Primary Benchmark:** `UCI Online Retail II` (`uci_online_retail_ii`, Score: **4.75 / 5.00**).

### Why UCI Online Retail II Was Selected
1. **Zero-Authentication Reproducibility:** Directly downloadable from UCI ML Repository (`CC BY 4.0`) without Kaggle credentials.
2. **Scale & Granularity:** >1.06M timestamped transactions across ~4,600+ distinct SKUs, 38+ countries, and ~106 weeks (Dec 2009 – Dec 2011).
3. **Commercial & Quality Realism:** Includes explicit cancellations (`Invoice` starting with `C` and negative quantities), unit prices, and missing customer IDs — matching real ERP data-quality challenges.
4. **Chronos-2 & Event Alignment:** 106-week history supports rolling-origin weekly backtesting, SBC intermittent demand segmentation, and alignment with 2009–2011 FRED macro/commodity series and documented UK/EU economic events.

## Candidate Dataset Comparison Matrix

| name                                       | license                          | requires_auth   |   approx_rows |   approx_skus | time_coverage                             | has_pricing   | has_cancellations   |   overall_score | selected_role       |
|:-------------------------------------------|:---------------------------------|:----------------|--------------:|--------------:|:------------------------------------------|:--------------|:--------------------|----------------:|:--------------------|
| UCI Online Retail II                       | CC BY 4.0                        | False           |       1067371 |          4600 | 2009-12-01 to 2011-12-09 (~106 weeks)     | True          | True                |            4.75 | PRIMARY_BENCHMARK   |
| DataCo Smart Supply Chain                  | CC BY 4.0                        | True            |        180519 |           118 | 2015-01-01 to 2018-01-31                  | True          | True                |            3.4  | SUPPORTED_SECONDARY |
| Historical Product Demand (Manufacturing)  | Database Contents License (DbCL) | True            |       1048575 |          2160 | 2011-01-08 to 2017-01-09 (core 2012-2016) | False         | False               |            3.2  | SUPPORTED_SECONDARY |
| M5 Forecasting Competition (Walmart)       | Competition Rules                | True            |      58327370 |          3049 | 2011-01-29 to 2016-06-19                  | True          | False               |            3.35 | SUPPORTED_ADAPTER   |
| Aerospace / Industrial B2B Public Datasets | Varies / Often restricted        | True            |         50000 |           200 | Varies                                    | False         | False               |            1.8  | NOT_SELECTED        |

## Notes on Secondary & Future Bray ERP Datasets
- `DataCo Smart Supply Chain`, `Historical Product Demand`, and `M5 Forecasting` are supported via configurable column mappings and upload/Kaggle adapters.
- All downstream forecasting, event intelligence, and dashboard modules consume the **Canonical Data Model** (`src/models/canonical.py`), ensuring zero hardcoding to UCI Online Retail II.