# Bray Demand Intelligence

**Predict Demand. Understand Markets. Explain Every Change.**

An enterprise-grade AI-powered demand forecasting, market event intelligence, scenario simulation, and forecast validation platform designed for **Bray International** (global industrial valve manufacturer).

## Key Capabilities

1. **Layered Lakehouse Data Engineering (`RAW -> BRONZE -> SILVER -> GOLD -> FORECAST -> EVENTS`)**:
   - DuckDB + Parquet analytical storage with dataset versioning, SHA-256 checksums, pipeline run audit logs, and configurable cancellation/return handling.
2. **Demand Intelligence & SBC Classification**:
   - Syntetos-Boylan-Croston (SBC) segmentation (`Smooth`, `Erratic`, `Intermittent`, `Lumpy`) using configurable `ADI=1.32` and `CV²=0.49` thresholds, plus leakage-free rolling anomaly detection.
3. **Chronos-2 Forecasting Engine & Benchmarks**:
   - Official `amazon/chronos-2` (`Chronos2Pipeline`) with model reuse, chunked batch inference, resumable checkpointing, and 80% prediction intervals (`p10`, `p50`, `p90`).
   - Benchmarked against **Moving Average**, **Seasonal Naive**, **Croston-SBA**, and **LightGBM** via chronological rolling-origin backtesting (`WAPE`, `MAE`, `RMSE`, `MASE`, `Bias`, `sMAPE`, and SKU win rate).
4. **Event Intelligence, Causal Impact & Scenario Lab**:
   - Ingests real FRED commodity/industrial time series (`DCOILWTICO`, `DCOILBRENTEU`, `PPIACO`, `INDPRO`) and documented historical events with source URLs.
   - Evaluates historical event impact via Before/After windows, Interrupted Time-Series (ITS) counterfactuals, and Difference-in-Differences (DiD).
   - Simulates forward-looking scenarios with transparent separation between Chronos-2 baseline and event adjustment, tracked in an **Event Prediction Register**.
5. **Enterprise 10-Page Streamlit Dashboard**:
   - Executive Overview, Demand Explorer, SKU Forecasting, Event Intelligence, Scenario Lab, Root Cause Analysis, Forecast Performance, Event Outcome Validation, Data & Pipeline Operations, and Model & System Configuration, unified by a dark slate palette and consistent forecast visualization.

## Quickstart

```bash
# 1. Install dependencies (Python 3.11+)
pip install -r requirements.txt

# 2. Run the end-to-end pipeline (ingests UCI Online Retail II, FRED events, runs Chronos-2 + backtesting)
python scripts/run_pipeline.py --max-skus 500

# 3. Launch the 10-page Enterprise Dashboard
streamlit run app/main.py

# 4. Run automated tests
python -m pytest -v
```

## Documentation
- [Architecture Overview](docs/ARCHITECTURE.md)
- [Canonical Data Dictionary](docs/DATA_DICTIONARY.md)
- [Bray ERP Integration Guide](docs/ERP_INTEGRATION.md)
- [Dataset Selection Report](reports/dataset_selection_report.md)
