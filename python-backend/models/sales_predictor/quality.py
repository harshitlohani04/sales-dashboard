from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def _missing_rate(dataframe: pd.DataFrame) -> dict[str, float]:
    if dataframe.empty:
        return {}
    return {
        column: round(float(rate), 4)
        for column, rate in dataframe.isna().mean().sort_values(ascending=False).items()
        if rate > 0
    }


def evaluate_raw_data_quality(
    dataframe: pd.DataFrame,
    target_column: str,
    date_column: str,
    grouping_columns: list[str],
) -> dict[str, Any]:
    target_series = pd.to_numeric(dataframe[target_column], errors="coerce")
    parsed_dates = pd.to_datetime(dataframe[date_column], errors="coerce", dayfirst=True)

    duplicated_rows = int(dataframe.duplicated().sum())
    duplicated_key_rows = (
        int(dataframe.duplicated(subset=grouping_columns + [date_column]).sum())
        if grouping_columns and date_column in dataframe.columns
        else 0
    )

    near_zero_threshold = 1.0
    result = {
        "row_count": int(len(dataframe)),
        "column_count": int(len(dataframe.columns)),
        "missing_rate_by_column": _missing_rate(dataframe),
        "duplicated_rows": duplicated_rows,
        "duplicated_rows_by_group_date": duplicated_key_rows,
        "invalid_target_rows": int(target_series.isna().sum()),
        "negative_target_rows": int((target_series < 0).fillna(False).sum()),
        "zero_target_rows": int((target_series == 0).fillna(False).sum()),
        "near_zero_target_rows": int((target_series.abs() <= near_zero_threshold).fillna(False).sum()),
        "date_parse_failures": int(parsed_dates.isna().sum()),
        "date_min": parsed_dates.min().strftime("%Y-%m-%d") if parsed_dates.notna().any() else None,
        "date_max": parsed_dates.max().strftime("%Y-%m-%d") if parsed_dates.notna().any() else None,
        "target_summary": {
            "min": float(target_series.min()) if target_series.notna().any() else None,
            "median": float(target_series.median()) if target_series.notna().any() else None,
            "mean": float(target_series.mean()) if target_series.notna().any() else None,
            "max": float(target_series.max()) if target_series.notna().any() else None,
        },
    }
    return result


def evaluate_transformed_data_quality(
    weekly_sales: pd.DataFrame,
    target_column: str,
    grouping_columns: list[str],
) -> dict[str, Any]:
    if weekly_sales.empty:
        return {
            "row_count": 0,
            "week_count": 0,
            "group_count": 0,
            "notes": ["No rows available after transformation."],
        }

    target_series = pd.to_numeric(weekly_sales[target_column], errors="coerce")
    grouped_lengths = (
        weekly_sales.groupby(grouping_columns, dropna=False).size().astype(int)
        if grouping_columns
        else pd.Series(dtype=int)
    )
    lag_columns = [column for column in weekly_sales.columns if "_lag_" in column]

    return {
        "row_count": int(len(weekly_sales)),
        "week_count": int(weekly_sales["week_start"].nunique()) if "week_start" in weekly_sales.columns else 0,
        "group_count": int(grouped_lengths.shape[0]),
        "sparse_groups_single_week": int((grouped_lengths <= 1).sum()) if not grouped_lengths.empty else 0,
        "median_weeks_per_group": float(grouped_lengths.median()) if not grouped_lengths.empty else 0.0,
        "mean_weeks_per_group": float(grouped_lengths.mean()) if not grouped_lengths.empty else 0.0,
        "missing_rate_by_column": _missing_rate(weekly_sales),
        "zero_target_rows": int((target_series == 0).fillna(False).sum()),
        "negative_target_rows": int((target_series < 0).fillna(False).sum()),
        "lag_zero_rate": {
            column: round(float((weekly_sales[column] == 0).mean()), 4)
            for column in lag_columns
        },
    }


def evaluate_split_quality(
    y_train: pd.Series,
    y_validation: pd.Series,
    y_test: pd.Series,
) -> dict[str, Any]:
    def summarize(series: pd.Series) -> dict[str, Any]:
        if series.empty:
            return {"count": 0, "mean": None, "median": None, "zero_rate": None}
        numeric = pd.to_numeric(series, errors="coerce")
        return {
            "count": int(len(series)),
            "mean": float(numeric.mean()) if numeric.notna().any() else None,
            "median": float(numeric.median()) if numeric.notna().any() else None,
            "zero_rate": round(float((numeric == 0).mean()), 4),
        }

    return {
        "train": summarize(y_train),
        "validation": summarize(y_validation),
        "test": summarize(y_test),
    }


def save_quality_report(
    report: dict[str, Any],
    output_path: str | Path,
) -> str:
    report_path = Path(output_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return str(report_path.resolve())


def build_data_quality_report(
    raw_quality: dict[str, Any],
    transformed_quality: dict[str, Any],
    split_quality: dict[str, Any] | None = None,
    metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    warnings: list[str] = []

    if raw_quality.get("date_parse_failures", 0) > 0:
        warnings.append("Some rows could not be parsed into dates.")
    if raw_quality.get("negative_target_rows", 0) > 0:
        warnings.append("Negative sales values are present and may distort training.")
    if raw_quality.get("near_zero_target_rows", 0) > 0:
        warnings.append("Near-zero target values are present; MAPE may be inflated.")
    if transformed_quality.get("sparse_groups_single_week", 0) > 0:
        warnings.append("Many product-store groups have only one week of history, so lag features are sparse.")
    if metrics is not None and metrics.get("mape", 0) > 100:
        warnings.append("MAPE is above 100; review zero-sales rows, sparse groups, and outliers.")

    return {
        "raw_quality": raw_quality,
        "transformed_quality": transformed_quality,
        "split_quality": split_quality,
        "metrics": metrics,
        "warnings": warnings,
    }

