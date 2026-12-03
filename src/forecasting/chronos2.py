"""Chronos-2 Forecasting Engine using the official amazon/chronos-2 Chronos2Pipeline.

Implements model reuse, chunked batch inference, resumable checkpointing,
GPU/CPU auto-detection, and SKU-level error isolation.
"""

from __future__ import annotations

from pathlib import Path
import time
import pandas as pd
import torch

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)

_PIPELINE_CACHE: dict[tuple[str, str], object] = {}


def resolve_device(device_pref: str = "auto") -> str:
    if device_pref == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return device_pref


def get_chronos2_pipeline(model_id: str = "amazon/chronos-2", device_pref: str = "auto"):
    """Load and cache Chronos2Pipeline once per process (never per SKU)."""
    from chronos import Chronos2Pipeline

    device = resolve_device(device_pref)
    cache_key = (model_id, device)
    if cache_key not in _PIPELINE_CACHE:
        t0 = time.perf_counter()
        logger.info("Loading Chronos-2 model '%s' on device='%s'...", model_id, device)
        pipeline = Chronos2Pipeline.from_pretrained(model_id, device_map=device)
        _PIPELINE_CACHE[cache_key] = pipeline
        logger.info("Loaded Chronos-2 in %.2fs", time.perf_counter() - t0)
    return _PIPELINE_CACHE[cache_key], device


def forecast_chronos2(
    context_df: pd.DataFrame,
    horizon: int = 4,
    context_length: int = 104,
    quantile_levels: list[float] | None = None,
    model_id: str = "amazon/chronos-2",
    device_pref: str = "auto",
    batch_size: int = 64,
    chunk_size: int = 250,
    checkpoint_dir: Path | None = None,
    run_tag: str = "latest",
) -> tuple[pd.DataFrame, dict]:
    """Run chunked, resumable Chronos-2 batch inference across all SKUs in context_df."""
    q_levels = quantile_levels or [0.1, 0.5, 0.9]
    pipeline, actual_device = get_chronos2_pipeline(model_id=model_id, device_pref=device_pref)

    df = context_df[["sku_id", "week_start", "demand"]].copy()
    df["week_start"] = pd.to_datetime(df["week_start"])
    df = df.sort_values(["sku_id", "week_start"])

    skus = df["sku_id"].unique().tolist()
    total_skus = len(skus)
    n_chunks = (total_skus + chunk_size - 1) // chunk_size

    if checkpoint_dir is not None:
        chunk_root = checkpoint_dir / run_tag
        chunk_root.mkdir(parents=True, exist_ok=True)
    else:
        chunk_root = None

    chunk_results: list[pd.DataFrame] = []
    failed_skus: list[dict] = []
    t_start = time.perf_counter()

    for chunk_idx in range(n_chunks):
        chunk_skus = skus[chunk_idx * chunk_size : (chunk_idx + 1) * chunk_size]
        chunk_file = (chunk_root / f"chunk_{chunk_idx:04d}.parquet") if chunk_root else None

        if chunk_file is not None and chunk_file.exists():
            chunk_results.append(pd.read_parquet(chunk_file))
            continue

        sub_df = df[df["sku_id"].isin(chunk_skus)].copy()
        try:
            pred_df = pipeline.predict_df(
                sub_df,
                prediction_length=horizon,
                quantile_levels=q_levels,
                id_column="sku_id",
                timestamp_column="week_start",
                target="demand",
                context_length=context_length,
                batch_size=batch_size,
            )
            standardized = _standardize_chronos_output(pred_df, horizon)
            if chunk_file is not None:
                standardized.to_parquet(chunk_file, index=False)
            chunk_results.append(standardized)
            logger.info(
                "Chronos-2 chunk %d/%d complete (%d SKUs)",
                chunk_idx + 1,
                n_chunks,
                len(chunk_skus),
            )
        except Exception as exc:
            logger.warning("Chronos-2 chunk %d failed (%s); isolating per-SKU...", chunk_idx, exc)
            for sku in chunk_skus:
                try:
                    sku_sub = sub_df[sub_df["sku_id"] == sku]
                    pred_df = pipeline.predict_df(
                        sku_sub,
                        prediction_length=horizon,
                        quantile_levels=q_levels,
                        id_column="sku_id",
                        timestamp_column="week_start",
                        target="demand",
                        context_length=context_length,
                        batch_size=1,
                    )
                    chunk_results.append(_standardize_chronos_output(pred_df, horizon))
                except Exception as sku_exc:
                    failed_skus.append({"sku_id": sku, "error": str(sku_exc)})

    elapsed = time.perf_counter() - t_start
    all_preds = pd.concat(chunk_results, ignore_index=True) if chunk_results else pd.DataFrame()
    meta = {
        "model_id": model_id,
        "device": actual_device,
        "total_skus_requested": total_skus,
        "skus_forecasted": int(all_preds["sku_id"].nunique()) if not all_preds.empty else 0,
        "failed_skus": len(failed_skus),
        "elapsed_seconds": round(elapsed, 2),
        "horizon": horizon,
        "context_length": context_length,
        "quantile_levels": q_levels,
    }
    logger.info("Chronos-2 inference finished: %s", meta)
    return all_preds, meta


def _standardize_chronos_output(pred_df: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Map Chronos2Pipeline.predict_df output columns into Bray's standard forecast schema."""
    out = pd.DataFrame()
    out["sku_id"] = pred_df["sku_id"].astype(str)
    ts_col = "week_start" if "week_start" in pred_df.columns else "timestamp"
    out["week_start"] = pd.to_datetime(pred_df[ts_col])
    out["horizon_step"] = out.groupby("sku_id").cumcount() + 1
    out["model_name"] = "Chronos-2"

    # predict_df returns 'predictions' (median/point) and string/float quantile columns ('0.1', '0.5', '0.9')
    p50_col = "0.5" if "0.5" in pred_df.columns else (0.5 if 0.5 in pred_df.columns else "predictions")
    p10_col = "0.1" if "0.1" in pred_df.columns else (0.1 if 0.1 in pred_df.columns else p50_col)
    p90_col = "0.9" if "0.9" in pred_df.columns else (0.9 if 0.9 in pred_df.columns else p50_col)

    out["forecast_p50"] = pd.to_numeric(pred_df[p50_col], errors="coerce").clip(lower=0.0)
    out["forecast_p10"] = pd.to_numeric(pred_df[p10_col], errors="coerce").clip(lower=0.0)
    out["forecast_p90"] = pd.to_numeric(pred_df[p90_col], errors="coerce").clip(lower=0.0)
    return out
