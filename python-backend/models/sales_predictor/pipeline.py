from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any
import logging

import pandas as pd

from .artifacts import load_training_artifacts
from .config import DEFAULT_ARTIFACT_DIR
from .inference import predict_prepared_data, score_sales_dataframe
from .logging_utils import get_pipeline_logger
from .quality import (
    build_data_quality_report,
    evaluate_raw_data_quality,
    evaluate_transformed_data_quality,
    save_quality_report,
)
from .recommender import recommend_sales_actions
from .preprocessing import transform_sales_data
from .training import train_and_validate_model


def train_from_csv(
    csv_path: str | Path,
    artifact_dir: str = DEFAULT_ARTIFACT_DIR,
    target_column: str | None = None,
    date_column: str | None = None,
    logger: logging.Logger | None = None,
):
    dataframe = pd.read_csv(csv_path)
    return train_and_validate_model(
        dataframe=dataframe,
        artifact_dir=artifact_dir,
        target_column=target_column,
        date_column=date_column,
        logger=logger,
    )


def recommendations_from_csv(
    csv_path: str | Path,
    artifact_dir: str = DEFAULT_ARTIFACT_DIR,
    store: str | None = None,
    target_increase_pct: float = 0.20,
    max_recommendations: int = 5,
    logger: logging.Logger | None = None,
) -> dict[str, Any]:
    dataframe = pd.read_csv(csv_path)
    return recommend_sales_actions(
        dataframe=dataframe,
        artifact_dir=artifact_dir,
        store=store,
        target_increase_pct=target_increase_pct,
        max_recommendations=max_recommendations,
        logger=logger,
    )


def run_data_quality_checks(
    csv_path: str | Path,
    artifact_dir: str = DEFAULT_ARTIFACT_DIR,
    target_column: str | None = None,
    date_column: str | None = None,
    logger: logging.Logger | None = None,
) -> dict[str, Any]:
    artifact_root = Path(artifact_dir)
    artifact_root.mkdir(parents=True, exist_ok=True)
    logger = logger or get_pipeline_logger(log_file=artifact_root / "pipeline.log")

    dataframe = pd.read_csv(csv_path)
    normalized, weekly_sales, inferred_target, inferred_date, grouping_columns = transform_sales_data(
        dataframe=dataframe,
        target_column=target_column,
        date_column=date_column,
        logger=logger,
    )
    raw_quality = evaluate_raw_data_quality(
        dataframe=normalized,
        target_column=inferred_target,
        date_column=inferred_date,
        grouping_columns=grouping_columns,
    )
    transformed_quality = evaluate_transformed_data_quality(
        weekly_sales=weekly_sales,
        target_column=inferred_target,
        grouping_columns=grouping_columns,
    )
    report = build_data_quality_report(
        raw_quality=raw_quality,
        transformed_quality=transformed_quality,
    )
    report_path = save_quality_report(report, artifact_root / "quality_report_pretraining.json")
    report["report_path"] = report_path
    return report


def training_summary(artifacts) -> dict[str, Any]:
    return asdict(artifacts)
