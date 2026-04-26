from __future__ import annotations

import logging

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer

from .artifacts import load_training_artifacts
from .config import DEFAULT_ARTIFACT_DIR
from .logging_utils import log_step
from .preprocessing import build_modeling_frame, transform_sales_data
from .xgboost_support import require_xgboost


def predict_prepared_data(
    feature_frame: pd.DataFrame,
    booster,
    preprocessor: ColumnTransformer,
    metadata: dict,
) -> np.ndarray:
    xgb = require_xgboost()
    required_columns = metadata["feature_columns"]
    prediction_frame = feature_frame.copy()
    missing_columns = [column for column in required_columns if column not in prediction_frame.columns]
    for column in missing_columns:
        prediction_frame[column] = 0
    prediction_frame = prediction_frame[required_columns]

    transformed = preprocessor.transform(prediction_frame)
    dmatrix = xgb.DMatrix(
        transformed,
        feature_names=preprocessor.get_feature_names_out().tolist(),
    )
    iteration_limit = metadata.get("best_iteration", 0) + 1
    return booster.predict(dmatrix, iteration_range=(0, iteration_limit))


def score_sales_dataframe(
    dataframe: pd.DataFrame,
    artifact_dir: str = DEFAULT_ARTIFACT_DIR,
    target_column: str | None = None,
    date_column: str | None = None,
    logger: logging.Logger | None = None,
) -> pd.DataFrame:
    booster, preprocessor, metadata = load_training_artifacts(artifact_dir)
    _, weekly_sales, inferred_target, _, _ = transform_sales_data(
        dataframe=dataframe,
        target_column=target_column or metadata["target_column"],
        date_column=date_column or metadata["date_column"],
        logger=logger,
    )
    if inferred_target != metadata["target_column"]:
        raise ValueError("The supplied target column does not match the trained model.")

    features, _, _ = build_modeling_frame(weekly_sales, metadata["target_column"])
    scored = weekly_sales.copy()
    scored["predicted_sales"] = predict_prepared_data(features, booster, preprocessor, metadata)
    log_step(logger, "score_sales_dataframe:complete", rows=len(scored))
    return scored
