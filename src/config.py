"""Central configuration loader for Bray Demand Intelligence."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class PathsConfig(BaseModel):
    data_dir: Path = PROJECT_ROOT / "data"
    raw_dir: Path = PROJECT_ROOT / "data/raw"
    bronze_dir: Path = PROJECT_ROOT / "data/bronze"
    silver_dir: Path = PROJECT_ROOT / "data/silver"
    gold_dir: Path = PROJECT_ROOT / "data/gold"
    features_dir: Path = PROJECT_ROOT / "data/features"
    forecasts_dir: Path = PROJECT_ROOT / "data/forecasts"
    events_dir: Path = PROJECT_ROOT / "data/events"
    duckdb_path: Path = PROJECT_ROOT / "data/bray_demand.duckdb"
    reports_dir: Path = PROJECT_ROOT / "reports"
    artifacts_dir: Path = PROJECT_ROOT / "artifacts"
    mlflow_uri: str = "mlruns"

    def ensure_dirs(self) -> None:
        for field_name in [
            "data_dir",
            "raw_dir",
            "bronze_dir",
            "silver_dir",
            "gold_dir",
            "features_dir",
            "forecasts_dir",
            "events_dir",
            "reports_dir",
            "artifacts_dir",
        ]:
            path = getattr(self, field_name)
            path.mkdir(parents=True, exist_ok=True)


class Chronos2Config(BaseModel):
    model_id: str = "amazon/chronos-2"
    device: str = "auto"
    batch_size: int = 64
    chunk_size: int = 250
    max_skus: int | None = None


class ForecastingConfig(BaseModel):
    frequency: str = "W"
    horizon: int = 4
    context_length: int = 104
    quantile_levels: list[float] = Field(default_factory=lambda: [0.1, 0.5, 0.9])
    chronos2: Chronos2Config = Field(default_factory=Chronos2Config)
    moving_average_window: int = 4
    croston_alpha: float = 0.1
    seasonal_naive_length: int = 52


class DemandAnalysisConfig(BaseModel):
    frequency: str = "W"
    sbc_adi_threshold: float = 1.32
    sbc_cv2_threshold: float = 0.49
    anomaly_z_threshold: float = 2.5


class BacktestingConfig(BaseModel):
    n_origins: int = 3
    horizon: int = 4
    step_size: int = 4
    min_train_weeks: int = 26


class Settings(BaseModel):
    app_name: str = "Bray Demand Intelligence"
    tagline: str = "Predict Demand. Understand Markets. Explain Every Change."
    version: str = "0.1.0"
    paths: PathsConfig = Field(default_factory=PathsConfig)
    ingestion: dict[str, Any] = Field(default_factory=dict)
    demand_analysis: DemandAnalysisConfig = Field(default_factory=DemandAnalysisConfig)
    forecasting: ForecastingConfig = Field(default_factory=ForecastingConfig)
    backtesting: BacktestingConfig = Field(default_factory=BacktestingConfig)
    events: dict[str, Any] = Field(default_factory=dict)


def load_settings(config_path: Path | None = None) -> Settings:
    """Load YAML configuration and resolve relative paths against PROJECT_ROOT."""
    cfg_file = config_path or (PROJECT_ROOT / "configs/settings.yaml")
    raw: dict[str, Any] = {}
    if cfg_file.exists():
        with open(cfg_file, "r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}

    paths_raw = raw.get("paths", {})
    resolved_paths = {}
    for k, v in paths_raw.items():
        if k == "mlflow_uri":
            resolved_paths[k] = str(PROJECT_ROOT / v) if not os.path.isabs(v) else v
        else:
            p = Path(v)
            resolved_paths[k] = p if p.is_absolute() else (PROJECT_ROOT / p)

    fc_raw = raw.get("forecasting", {})
    fc_cfg = ForecastingConfig(
        frequency=fc_raw.get("frequency", "W"),
        horizon=fc_raw.get("horizon", 4),
        context_length=fc_raw.get("context_length", 104),
        quantile_levels=fc_raw.get("quantile_levels", [0.1, 0.5, 0.9]),
        chronos2=Chronos2Config(**fc_raw.get("chronos2", {})),
        moving_average_window=fc_raw.get("moving_average", {}).get("window", 4),
        croston_alpha=fc_raw.get("croston_sba", {}).get("alpha", 0.1),
        seasonal_naive_length=fc_raw.get("seasonal_naive", {}).get("season_length", 52),
    )

    settings = Settings(
        app_name=raw.get("app", {}).get("name", "Bray Demand Intelligence"),
        tagline=raw.get("app", {}).get("tagline", "Predict Demand. Understand Markets. Explain Every Change."),
        version=raw.get("app", {}).get("version", "0.1.0"),
        paths=PathsConfig(**resolved_paths),
        ingestion=raw.get("ingestion", {}),
        demand_analysis=DemandAnalysisConfig(**raw.get("demand_analysis", {})),
        forecasting=fc_cfg,
        backtesting=BacktestingConfig(**raw.get("backtesting", {})),
        events=raw.get("events", {}),
    )
    settings.paths.ensure_dirs()
    return settings


def load_column_mappings(mapping_path: Path | None = None) -> dict[str, dict[str, str]]:
    """Load dataset-to-canonical column mappings."""
    path = mapping_path or (PROJECT_ROOT / "configs/column_mappings.yaml")
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}
