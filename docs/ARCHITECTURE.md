# Architecture Documentation — Bray Demand Intelligence

## 1. Five Interconnected Intelligence Layers

1. **Data Intelligence (`src/ingestion/`, `src/validation/`, `src/storage/`)**
   - Acquires public benchmark data (`uci_online_retail_ii`) or Bray ERP exports (`ERPAdapter`), maps to the Canonical Data Model (`src/models/canonical.py`), validates dates/SKUs/duplicates/cancellations, and persists to versioned Parquet + DuckDB (`data/bray_demand.duckdb`).
2. **Forecasting Intelligence (`src/forecasting/`, `src/features/`, `src/backtesting/`)**
   - Generates leakage-free causal lag/rolling features, runs `amazon/chronos-2` (`Chronos2Pipeline`) in chunked resumable batches, and benchmarks against Moving Average, Seasonal Naive, Croston-SBA, and LightGBM across chronological rolling-origin folds.
3. **Event Intelligence (`src/event_intelligence/`)**
   - Ingests FRED macroeconomic/commodity series and documented historical events with strict `MarketEventRecord` Pydantic validation and source URLs.
4. **Causal & Impact Intelligence (`src/event_impact/`, `src/scenario_engine/`)**
   - Runs Interrupted Time-Series (ITS) and Difference-in-Differences (DiD) around historical events and separates forward-looking scenario adjustments from Chronos-2 baseline forecasts.
5. **Validation Intelligence (`src/evaluation/`, `src/monitoring/`)**
   - Tracks portfolio & SKU-level forecast accuracy (`WAPE`, `MAE`, `RMSE`, `MASE`, `Bias`, `sMAPE`) and evaluates registered event predictions against observed post-event demand (`Event Prediction Register`).

## 2. Lakehouse Storage Layout

- `data/raw/` — Immutable downloaded source files + SHA-256 cached Parquet.
- `data/bronze/` — Raw ingested tables with ingestion metadata.
- `data/silver/` — Cleaned, deduplicated canonical transactions + `failed_records.parquet`.
- `data/gold/` — Dense weekly SKU demand (`weekly_sku_demand.parquet`), SKU profiles (`sku_demand_profiles.parquet`), and demand anomalies (`demand_anomalies.parquet`).
- `data/forecasts/` — Backtest predictions, model leaderboard, Chronos-2 chunk checkpoints, and production future forecasts.
- `data/events/` — `market_events.parquet`, `fred_macro_series.parquet`, and `event_prediction_register.parquet`.
- `data/bray_demand.duckdb` — DuckDB analytical database registering all layers + `pipeline_runs` audit log.
