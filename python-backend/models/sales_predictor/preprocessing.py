from __future__ import annotations

import logging
from typing import Iterable

import pandas as pd
import re

from .config import (
    DATE_COLUMN_CANDIDATES,
    DEFAULT_TARGET_CANDIDATES,
    NUMERIC_AGGREGATIONS,
    PRODUCT_DIMENSIONS,
    SIZE_MAPPING
)
from .logging_utils import log_step


def _make_unique_columns(columns: Iterable[str]) -> list[str]:
    counts: dict[str, int] = {}
    unique_columns: list[str] = []
    for column in columns:
        normalized = (
            str(column)
            .strip()
            .lower()
            .replace("%", "pct")
            .replace("-", "_")
            .replace("/", "_")
            .replace(" ", "_")
        )
        normalized = "".join(ch for ch in normalized if ch.isalnum() or ch == "_")
        normalized = normalized or "column"
        if normalized not in counts:
            counts[normalized] = 0
            unique_columns.append(normalized)
            continue
        counts[normalized] += 1
        unique_columns.append(f"{normalized}_{counts[normalized]}")
    return unique_columns


def normalize_sales_dataframe(
    dataframe: pd.DataFrame,
    logger: logging.Logger | None = None,
) -> pd.DataFrame:
    normalized = dataframe.copy()
    normalized.columns = _make_unique_columns(normalized.columns)
    if "store" in normalized.columns:
        normalized["store_id"] = normalized["store"].fillna("").astype(str).apply(extract_store_id)
    if "size" in normalized.columns:
        original_size = normalized["size"].copy()
        normalized["size_type"] = original_size.apply(create_size_type)
        normalized["size"] = original_size.apply(process_size)
    log_step(
        logger,
        "normalize_sales_dataframe",
        rows=len(normalized),
        columns=len(normalized.columns),
    )
    return normalized


def infer_target_column(dataframe: pd.DataFrame, target_column: str | None = None) -> str:
    if target_column is not None:
        normalized_target = _make_unique_columns([target_column])[0]
        if normalized_target not in dataframe.columns:
            raise ValueError(f"Target column '{target_column}' was not found in the data.")
        return normalized_target

    for candidate in DEFAULT_TARGET_CANDIDATES:
        if candidate in dataframe.columns:
            return candidate
    raise ValueError(
        "Unable to infer the regression target. Pass `target_column` explicitly."
    )


def infer_date_column(dataframe: pd.DataFrame, date_column: str | None = None) -> str:
    if date_column is not None:
        normalized_date = _make_unique_columns([date_column])[0]
        if normalized_date not in dataframe.columns:
            raise ValueError(f"Date column '{date_column}' was not found in the data.")
        return normalized_date

    for candidate in DATE_COLUMN_CANDIDATES:
        if candidate in dataframe.columns:
            return candidate
    raise ValueError("Unable to infer a transaction date column.")


def _safe_numeric(dataframe: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    casted = dataframe.copy()
    for column in columns:
        if column in casted.columns:
            casted[column] = pd.to_numeric(casted[column], errors="coerce")
    return casted


def create_lag_features(
    weekly_sales: pd.DataFrame,
    grouping_columns: list[str],
    target_column: str,
    lag_periods: tuple[int, ...] = (1, 2, 3),
) -> pd.DataFrame:
    if "week_start" not in weekly_sales.columns:
        raise ValueError("Expected 'week_start' in weekly sales data before creating lags.")

    lagged = weekly_sales.sort_values(grouping_columns + ["week_start"]).copy()
    group_frame = lagged.groupby(grouping_columns, dropna=False)

    for lag in lag_periods:
        lagged[f"{target_column}_lag_{lag}"] = group_frame[target_column].shift(lag)

    lagged[f"{target_column}_rolling_mean_4"] = (
        group_frame[target_column]
        .transform(lambda series: series.shift(1).rolling(window=4, min_periods=1).mean())
    )
    lagged[f"{target_column}_rolling_std_4"] = (
        group_frame[target_column]
        .transform(lambda series: series.shift(1).rolling(window=4, min_periods=2).std())
    )
    lagged["weeks_since_first_sale"] = group_frame.cumcount()
    lagged["previous_week_sales"] = lagged[f"{target_column}_lag_1"]
    lagged["current_week_sales"] = lagged[target_column]
    return lagged


def extract_store_id(store_name: str) -> int:
    store_id = re.findall(r"\d+", store_name)
    return int(store_id[0]) if store_id else -1


def process_size(size):
    if isinstance(size, (int, float)) and not pd.isna(size):
        return float(size)
    if isinstance(size, str):
        size = size.strip().upper()
        if size in SIZE_MAPPING:
            return float(SIZE_MAPPING[size])
        numeric_part = re.findall(r"\d+", size)
        if numeric_part:
            nums = [int(num) for num in numeric_part]
            return float(sum(nums) / len(nums))
    return 0


def create_size_type(size):
    if isinstance(size, (int, float)) and not pd.isna(size):
        return "numeric"
    if isinstance(size, str):
        size = size.strip().upper()
        if size in SIZE_MAPPING:
            return "apparel"
        if re.search(r"\d", size):
            return "accessories"
    return "unknown"


def transform_sales_data(
    dataframe: pd.DataFrame,
    target_column: str | None = None,
    date_column: str | None = None,
    logger: logging.Logger | None = None,
) -> tuple[pd.DataFrame, str, str, list[str]]:
    log_step(logger, "transform_sales_data:start", input_rows=len(dataframe))
    normalized = normalize_sales_dataframe(dataframe, logger=logger)
    inferred_target = infer_target_column(normalized, target_column)
    inferred_date = infer_date_column(normalized, date_column)
    log_step(
        logger,
        "transform_sales_data:inferred_columns",
        target_column=inferred_target,
        date_column=inferred_date,
    )

    numeric_candidates = [inferred_target, *NUMERIC_AGGREGATIONS.keys()]
    normalized = _safe_numeric(normalized, numeric_candidates)
    normalized[inferred_date] = pd.to_datetime(
        normalized[inferred_date], errors="coerce", dayfirst=True
    )
    transformed = normalized.dropna(subset=[inferred_date, inferred_target]).copy()
    log_step(
        logger,
        "transform_sales_data:drop_invalid_rows",
        remaining_rows=len(transformed),
        removed_rows=len(normalized) - len(transformed),
    )
    transformed["week_start"] = (
        transformed[inferred_date].dt.to_period("W").apply(lambda period: period.start_time)
    )

    grouping_columns = [column for column in PRODUCT_DIMENSIONS if column in transformed.columns]
    if not grouping_columns:
        raise ValueError("No grouping columns were found for weekly sales aggregation.")
    log_step(
        logger,
        "transform_sales_data:grouping_columns",
        grouping_columns="|".join(grouping_columns),
        count=len(grouping_columns),
    )

    aggregation_map = {inferred_target: "sum"}
    for column, operation in NUMERIC_AGGREGATIONS.items():
        if column in transformed.columns and column != inferred_target:
            aggregation_map[column] = operation

    weekly_sales = (
        transformed.groupby(grouping_columns + ["week_start"], dropna=False)
        .agg(aggregation_map)
        .reset_index()
    )
    log_step(
        logger,
        "transform_sales_data:weekly_aggregation",
        weekly_rows=len(weekly_sales),
        unique_weeks=weekly_sales["week_start"].nunique(),
    )
    weekly_sales = create_lag_features(weekly_sales, grouping_columns, inferred_target)

    weekly_sales["year"] = weekly_sales["week_start"].dt.year
    weekly_sales["month_num"] = weekly_sales["week_start"].dt.month
    weekly_sales["quarter"] = weekly_sales["week_start"].dt.quarter
    weekly_sales["weekofyear"] = weekly_sales["week_start"].dt.isocalendar().week.astype(int)

    numeric_fill_columns = [
        column
        for column in weekly_sales.columns
        if column.startswith(f"{inferred_target}_lag_")
        or column.startswith(f"{inferred_target}_rolling_")
        or column in {"previous_week_sales", "weeks_since_first_sale"}
    ]
    weekly_sales[numeric_fill_columns] = weekly_sales[numeric_fill_columns].fillna(0.0)
    log_step(
        logger,
        "transform_sales_data:complete",
        weekly_rows=len(weekly_sales),
        feature_columns=len(weekly_sales.columns),
    )

    return normalized, weekly_sales, inferred_target, inferred_date, grouping_columns


def build_modeling_frame(
    weekly_sales: pd.DataFrame,
    target_column: str,
) -> tuple[pd.DataFrame, pd.Series, list[str]]:
    modeling_frame = weekly_sales.copy()
    feature_columns = [
        column
        for column in modeling_frame.columns
        if column not in {target_column, "week_start", "current_week_sales"}
    ]
    features = modeling_frame[feature_columns]
    target = modeling_frame[target_column]
    return features, target, feature_columns
