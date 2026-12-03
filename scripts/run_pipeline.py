"""End-to-End Pipeline Runner for Bray Demand Intelligence.

Executes:
1. Dataset Discovery Report
2. Raw -> Bronze -> Silver -> Gold Lakehouse Ingestion & Quality Validation
3. Historical Demand Analysis, SBC Classification & Anomaly Detection
4. Rolling-Origin Backtesting (Chronos-2, Moving Average, Seasonal Naive, Croston-SBA, LightGBM)
5. Production Future Forecasts (Chronos-2 + Baselines)
6. Event Intelligence (FRED + Documented Historical Events) & Event Prediction Register
7. MLflow Run Logging
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import uuid

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import mlflow
import pandas as pd

from src.backtesting.rolling_origin import run_rolling_origin_backtest
from src.config import load_settings
from src.demand_analysis.analyzer import compute_sku_demand_profiles, detect_demand_anomalies
from src.evaluation.metrics import build_model_leaderboard, compare_models_sku_level
from src.event_intelligence.event_pipeline import build_event_store
from src.forecasting.chronos2 import forecast_chronos2
from src.forecasting.croston import forecast_croston_sba
from src.forecasting.lightgbm_challenger import forecast_lightgbm_global
from src.forecasting.moving_average import forecast_moving_average, forecast_seasonal_naive
from src.ingestion.dataset_discovery import export_dataset_assessment_report
from src.ingestion.erp_adapter import ERPAdapter
from src.ingestion.public_data_loader import load_uci_online_retail_ii
from src.monitoring.event_validation import build_event_prediction_register
from src.storage.lakehouse import LakehouseStorage
from src.utils.logging_utils import get_logger
from src.validation.quality import validate_and_clean_to_silver

logger = get_logger("bray.pipeline")


def main(max_skus: int | None = None, skip_backtest: bool = False) -> None:
    settings = load_settings()
    lake = LakehouseStorage(settings.paths)
    run_id = f"RUN-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    logger.info("=== Starting Bray Demand Intelligence Pipeline (%s) ===", run_id)

    # 1. Dataset Discovery Report
    export_dataset_assessment_report(settings.paths.reports_dir / "dataset_selection_report.md")

    # 2. Raw Ingestion -> Bronze
    uci_cfg = settings.ingestion.get("uci_online_retail_ii", {})
    raw_df, dataset_version = load_uci_online_retail_ii(
        settings.paths.raw_dir,
        uci_cfg.get("url", "https://archive.ics.uci.edu/ml/machine-learning-databases/00502/online_retail_II.xlsx"),
    )
    lake.write_parquet(raw_df, "bronze", "uci_online_retail_ii_raw")
    lake.log_pipeline_run(run_id, "BRONZE_INGESTION", "SUCCESS", dataset_version, {"rows": len(raw_df)})

    # 3. Canonical Mapping & Silver Validation
    adapter = ERPAdapter("uci_online_retail_ii")
    canonical_df = adapter.map_to_canonical(raw_df)
    silver_df, dq_report, failed_df = validate_and_clean_to_silver(
        canonical_df,
        run_id=run_id,
        dataset_version=dataset_version,
        data_source="uci_online_retail_ii",
        cancellation_policy=settings.ingestion.get("cancellation_policy", "net_demand_non_negative"),
    )
    silver_path = lake.write_parquet(silver_df, "silver", "transactions_clean")
    lake.register_parquet_table("silver_transactions", silver_path)
    if not failed_df.empty:
        lake.write_parquet(failed_df, "silver", "failed_records")
    lake.save_quality_report(dq_report)
    lake.log_pipeline_run(run_id, "SILVER_VALIDATION", "SUCCESS", dataset_version, dq_report.model_dump(mode="json"))

    # 4. Gold Weekly Demand Aggregation
    weekly_df, sku_meta = lake.build_gold_weekly_demand(silver_df)

    # 5. Demand Analysis, SBC Classification & Anomaly Detection
    profiles_df = compute_sku_demand_profiles(
        weekly_df,
        sku_meta=sku_meta,
        adi_threshold=settings.demand_analysis.sbc_adi_threshold,
        cv2_threshold=settings.demand_analysis.sbc_cv2_threshold,
        min_history_weeks=settings.ingestion.get("min_history_weeks", 12),
    )
    prof_path = lake.write_parquet(profiles_df, "gold", "sku_demand_profiles")
    lake.register_parquet_table("gold_sku_profiles", prof_path)

    anomalies_df = detect_demand_anomalies(weekly_df, z_threshold=settings.demand_analysis.anomaly_z_threshold)
    anom_path = lake.write_parquet(anomalies_df, "gold", "demand_anomalies")
    lake.register_parquet_table("gold_demand_anomalies", anom_path)

    # Select forecast-eligible SKUs (ordered by total_demand descending if max_skus cap is set)
    eligible_df = profiles_df[profiles_df["is_forecast_eligible"]].sort_values("total_demand", ascending=False)
    eligible_skus = eligible_df["sku_id"].tolist()
    if max_skus is not None:
        eligible_skus = eligible_skus[:max_skus]
        logger.info("Applying max_skus=%d cap (out of %d eligible SKUs)", len(eligible_skus), len(eligible_df))

    # 6. Rolling-Origin Backtesting
    horizon = settings.forecasting.horizon
    if not skip_backtest:
        bt_eval = run_rolling_origin_backtest(
            weekly_df=weekly_df,
            eligible_skus=eligible_skus,
            n_origins=settings.backtesting.n_origins,
            horizon=horizon,
            step_size=settings.backtesting.step_size,
            min_train_weeks=settings.backtesting.min_train_weeks,
            chronos_model_id=settings.forecasting.chronos2.model_id,
            chronos_device=settings.forecasting.chronos2.device,
            chronos_batch_size=settings.forecasting.chronos2.batch_size,
            chronos_chunk_size=settings.forecasting.chronos2.chunk_size,
            context_length=settings.forecasting.context_length,
            checkpoint_dir=settings.paths.forecasts_dir / "checkpoints",
        )
        bt_eval = bt_eval.merge(profiles_df[["sku_id", "sbc_class", "product_family", "primary_country"]], on="sku_id", how="left")
        bt_path = lake.write_parquet(bt_eval, "forecasts", "backtest_predictions")
        lake.register_parquet_table("backtest_predictions", bt_path)

        leaderboard = build_model_leaderboard(bt_eval)
        lb_path = lake.write_parquet(leaderboard, "forecasts", "model_leaderboard")
        lake.register_parquet_table("model_leaderboard", lb_path)

        sku_comp, comp_summary = compare_models_sku_level(bt_eval, "Chronos-2", "MovingAverage")
        if not sku_comp.empty:
            lake.write_parquet(sku_comp, "forecasts", "chronos2_vs_ma_sku")
        (settings.paths.reports_dir / "chronos2_vs_ma_summary.json").write_text(
            json.dumps(comp_summary, indent=2), encoding="utf-8"
        )
        logger.info("Model Leaderboard:\n%s", leaderboard.to_string(index=False))
        logger.info("Chronos-2 vs MovingAverage Summary: %s", comp_summary)
    else:
        leaderboard = pd.DataFrame()
        comp_summary = {}

    # 7. Future Production Forecasts (Chronos-2 + Baselines)
    context_df = weekly_df[weekly_df["sku_id"].isin(eligible_skus)].copy()
    ch_future, ch_meta = forecast_chronos2(
        context_df,
        horizon=horizon,
        context_length=settings.forecasting.context_length,
        quantile_levels=settings.forecasting.quantile_levels,
        model_id=settings.forecasting.chronos2.model_id,
        device_pref=settings.forecasting.chronos2.device,
        batch_size=settings.forecasting.chronos2.batch_size,
        chunk_size=settings.forecasting.chronos2.chunk_size,
        checkpoint_dir=settings.paths.forecasts_dir / "checkpoints",
        run_tag=f"future_{dataset_version}",
    )
    ma_future = forecast_moving_average(context_df, horizon=horizon, window=settings.forecasting.moving_average_window)
    sn_future = forecast_seasonal_naive(context_df, horizon=horizon, season_length=settings.forecasting.seasonal_naive_length)
    cr_future = forecast_croston_sba(context_df, horizon=horizon, alpha=settings.forecasting.croston_alpha)
    lgb_future = forecast_lightgbm_global(context_df, horizon=horizon)

    future_all = pd.concat([ch_future, ma_future, sn_future, cr_future, lgb_future], ignore_index=True)
    future_all["run_id"] = run_id
    future_all["generated_at"] = datetime.now(timezone.utc)
    fut_path = lake.write_parquet(future_all, "forecasts", "future_forecasts")
    lake.register_parquet_table("future_forecasts", fut_path)
    (settings.paths.reports_dir / "chronos2_run_meta.json").write_text(json.dumps(ch_meta, indent=2), encoding="utf-8")

    # 8. Event Intelligence & Event Prediction Register
    events_df, fred_df = build_event_store(settings.events.get("fred_series", {}), settings.paths.events_dir)
    if not events_df.empty:
        lake.register_parquet_table("market_events", settings.paths.events_dir / "market_events.parquet")
    if not fred_df.empty:
        lake.register_parquet_table("fred_macro_series", settings.paths.events_dir / "fred_macro_series.parquet")

    reg_df = build_event_prediction_register(events_df, weekly_df, settings.paths.events_dir)
    if not reg_df.empty:
        lake.register_parquet_table("event_prediction_register", settings.paths.events_dir / "event_prediction_register.parquet")

    # 9. MLflow Tracking (SQLite backend for MLflow 3.x compatibility)
    mlflow_db = str((PROJECT_ROOT / "mlflow.db")).replace("\\", "/")
    mlflow.set_tracking_uri(f"sqlite:///{mlflow_db}")
    mlflow.set_experiment("bray-demand-intelligence")
    with mlflow.start_run(run_name=run_id):
        mlflow.log_params(
            {
                "dataset": "uci_online_retail_ii",
                "dataset_version": dataset_version,
                "eligible_skus": len(eligible_skus),
                "horizon": horizon,
                "chronos_model": settings.forecasting.chronos2.model_id,
                "device": ch_meta.get("device", "cpu"),
            }
        )
        if comp_summary:
            mlflow.log_metrics(
                {
                    "chronos2_wape": float(comp_summary.get("primary_wape", 0.0)),
                    "moving_avg_wape": float(comp_summary.get("baseline_wape", 0.0)),
                    "wape_pct_improvement": float(comp_summary.get("wape_pct_improvement", 0.0)),
                    "sku_win_rate_pct": float(comp_summary.get("sku_win_rate_pct", 0.0)),
                }
            )
        mlflow.log_artifact(str(settings.paths.reports_dir / "data_quality_report.json"))
        mlflow.log_artifact(str(settings.paths.reports_dir / "dataset_selection_report.md"))

    lake.log_pipeline_run(run_id, "FULL_PIPELINE", "SUCCESS", dataset_version, {"skus_forecasted": len(eligible_skus)})
    logger.info("=== Pipeline %s completed successfully ===", run_id)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Bray Demand Intelligence Pipeline")
    parser.add_argument("--max-skus", type=int, default=None, help="Optional cap on eligible SKUs for faster CPU runs")
    parser.add_argument("--skip-backtest", action="store_true", help="Skip rolling-origin backtest")
    args = parser.parse_args()
    main(max_skus=args.max_skus, skip_backtest=args.skip_backtest)
