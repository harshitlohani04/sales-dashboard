from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from .artifacts import save_training_artifacts
from .config import DEFAULT_ARTIFACT_DIR
from .logging_utils import get_pipeline_logger, log_step
from .preprocessing import build_modeling_frame, transform_sales_data
from .quality import (
    build_data_quality_report,
    evaluate_raw_data_quality,
    evaluate_split_quality,
    evaluate_transformed_data_quality,
    save_quality_report,
)
from .schemas import TrainingArtifacts
from .xgboost_support import require_xgboost


def temporal_train_validation_test_split(
    features: pd.DataFrame,
    target: pd.Series,
    week_index: pd.Series,
    validation_fraction: float = 0.2,
    test_fraction: float = 0.1,
) -> dict[str, Any]:
    unique_weeks = sorted(pd.Series(week_index).dropna().unique())
    if len(unique_weeks) < 3:
        raise ValueError("At least three distinct weeks are required for train/validation/test split.")

    total_weeks = len(unique_weeks)
    test_count = max(1, int(round(total_weeks * test_fraction)))
    validation_count = max(1, int(round(total_weeks * validation_fraction)))
    train_count = total_weeks - validation_count - test_count
    if train_count < 1:
        raise ValueError("Not enough weekly periods for the requested validation/test split.")

    train_weeks = set(unique_weeks[:train_count])
    validation_weeks = set(unique_weeks[train_count : train_count + validation_count])
    test_weeks = set(unique_weeks[train_count + validation_count :])

    masks = {
        "train": week_index.isin(train_weeks),
        "validation": week_index.isin(validation_weeks),
        "test": week_index.isin(test_weeks),
    }
    return {
        "X_train": features.loc[masks["train"]].reset_index(drop=True),
        "y_train": target.loc[masks["train"]].reset_index(drop=True),
        "X_validation": features.loc[masks["validation"]].reset_index(drop=True),
        "y_validation": target.loc[masks["validation"]].reset_index(drop=True),
        "X_test": features.loc[masks["test"]].reset_index(drop=True),
        "y_test": target.loc[masks["test"]].reset_index(drop=True),
    }


def build_preprocessor(features: pd.DataFrame) -> ColumnTransformer:
    numeric_columns = features.select_dtypes(include=[np.number, "bool"]).columns.tolist()
    categorical_columns = [column for column in features.columns if column not in numeric_columns]

    numeric_pipeline = Pipeline(
        steps=[("imputer", SimpleImputer(strategy="median"))]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, numeric_columns),
            ("categorical", categorical_pipeline, categorical_columns),
        ]
    )


def evaluate_regression_metrics(actual: pd.Series, predicted: np.ndarray) -> dict[str, float]:
    rmse = root_mean_squared_error(actual, predicted)
    mae = mean_absolute_error(actual, predicted)
    r2 = r2_score(actual, predicted)
    actual_array = actual.to_numpy()
    denominator = np.clip(np.abs(actual_array), 1.0, None)
    mape = float(
        np.mean(np.abs((actual_array - predicted) / denominator))
        * 100
    )
    smape = float(
        np.mean(
            200 * np.abs(predicted - actual_array)
            / np.clip(np.abs(actual_array) + np.abs(predicted), 1.0, None)
        )
    )
    wape = float(
        np.sum(np.abs(actual_array - predicted))
        / np.clip(np.sum(np.abs(actual_array)), 1.0, None)
        * 100
    )
    return {
        "rmse": float(rmse),
        "mae": float(mae),
        "r2": float(r2),
        "mape": float(mape),
        "smape": float(smape),
        "wape": float(wape),
        "zero_actual_rate": round(float((actual_array == 0).mean()), 4),
    }


def train_and_validate_model(
    dataframe: pd.DataFrame,
    artifact_dir: str = DEFAULT_ARTIFACT_DIR,
    target_column: str | None = None,
    date_column: str | None = None,
    logger: logging.Logger | None = None,
) -> TrainingArtifacts:
    xgb = require_xgboost()
    artifact_root = Path(artifact_dir)
    artifact_root.mkdir(parents=True, exist_ok=True)
    logger = logger or get_pipeline_logger(
        log_file=artifact_root / "pipeline.log",
    )

    log_step(logger, "train_and_validate_model:start", input_rows=len(dataframe))
    normalized_dataframe, weekly_sales, inferred_target, inferred_date, grouping_columns = transform_sales_data(
        dataframe=dataframe,
        target_column=target_column,
        date_column=date_column,
        logger=logger,
    )
    raw_quality = evaluate_raw_data_quality(
        dataframe=normalized_dataframe,
        target_column=inferred_target,
        date_column=inferred_date,
        grouping_columns=grouping_columns,
    )
    transformed_quality = evaluate_transformed_data_quality(
        weekly_sales=weekly_sales,
        target_column=inferred_target,
        grouping_columns=grouping_columns,
    )
    log_step(
        logger,
        "train_and_validate_model:data_quality",
        raw_rows=raw_quality["row_count"],
        weekly_rows=transformed_quality["row_count"],
        single_week_groups=transformed_quality.get("sparse_groups_single_week", 0),
    )
    features, target, feature_columns = build_modeling_frame(weekly_sales, inferred_target)
    log_step(
        logger,
        "train_and_validate_model:modeling_frame",
        rows=len(features),
        feature_count=len(feature_columns),
    )
    split_data = temporal_train_validation_test_split(
        features=features,
        target=target,
        week_index=weekly_sales["week_start"],
    )
    split_quality = evaluate_split_quality(
        y_train=split_data["y_train"],
        y_validation=split_data["y_validation"],
        y_test=split_data["y_test"],
    )
    log_step(
        logger,
        "train_and_validate_model:split",
        train_rows=len(split_data["X_train"]),
        validation_rows=len(split_data["X_validation"]),
        test_rows=len(split_data["X_test"]),
    )

    preprocessor = build_preprocessor(split_data["X_train"])
    X_train = preprocessor.fit_transform(split_data["X_train"])
    X_validation = preprocessor.transform(split_data["X_validation"])
    X_test = preprocessor.transform(split_data["X_test"])
    log_step(
        logger,
        "train_and_validate_model:preprocessor_complete",
        transformed_train_rows=X_train.shape[0],
        transformed_feature_count=X_train.shape[1],
    )

    transformed_feature_names = preprocessor.get_feature_names_out().tolist()
    dtrain = xgb.DMatrix(X_train, label=split_data["y_train"], feature_names=transformed_feature_names)
    dvalidation = xgb.DMatrix(
        X_validation,
        label=split_data["y_validation"],
        feature_names=transformed_feature_names,
    )
    dtest = xgb.DMatrix(X_test, label=split_data["y_test"], feature_names=transformed_feature_names)

    booster = xgb.train(
        params={
            "objective": "reg:squarederror",
            "eval_metric": "rmse",
            "eta": 0.05,
            "max_depth": 8,
            "subsample": 0.85,
            "colsample_bytree": 0.85,
            "min_child_weight": 3,
            "seed": 42,
        },
        dtrain=dtrain,
        num_boost_round=2000,
        evals=[(dtrain, "train"), (dvalidation, "validation")],
        early_stopping_rounds=50,
        verbose_eval=False,
    )

    best_iteration = int(booster.best_iteration)
    test_predictions = booster.predict(dtest, iteration_range=(0, best_iteration + 1))
    metrics = evaluate_regression_metrics(split_data["y_test"], test_predictions)
    log_step(
        logger,
        "train_and_validate_model:metrics",
        rmse=round(metrics["rmse"], 4),
        mae=round(metrics["mae"], 4),
        r2=round(metrics["r2"], 4),
        mape=round(metrics["mape"], 4),
        wape=round(metrics["wape"], 4),
    )

    metadata = {
        "target_column": inferred_target,
        "date_column": inferred_date,
        "feature_columns": feature_columns,
        "grouping_columns": grouping_columns,
        "metrics": metrics,
        "best_iteration": best_iteration,
    }
    booster_path, preprocessor_path, metadata_path = save_training_artifacts(
        booster=booster,
        preprocessor=preprocessor,
        metadata=metadata,
        artifact_dir=artifact_dir,
    )
    quality_report = build_data_quality_report(
        raw_quality=raw_quality,
        transformed_quality=transformed_quality,
        split_quality=split_quality,
        metrics=metrics,
    )
    quality_report_path = save_quality_report(
        quality_report,
        artifact_root / "quality_report.json",
    )
    metadata["quality_report_path"] = quality_report_path
    Path(metadata_path).write_text(__import__("json").dumps(metadata, indent=2), encoding="utf-8")
    log_step(logger, "train_and_validate_model:artifacts_saved", artifact_dir=str(artifact_root.resolve()))
    log_step(logger, "train_and_validate_model:quality_report_saved", path=quality_report_path)

    return TrainingArtifacts(
        artifact_dir=artifact_dir,
        booster_path=booster_path,
        preprocessor_path=preprocessor_path,
        metadata_path=metadata_path,
        metrics=metrics,
        target_column=inferred_target,
        date_column=inferred_date,
        feature_columns=feature_columns,
        grouping_columns=grouping_columns,
        best_iteration=best_iteration,
    )
