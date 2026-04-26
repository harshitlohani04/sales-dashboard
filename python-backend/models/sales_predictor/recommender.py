from __future__ import annotations

from typing import Any
import logging

import pandas as pd

from .artifacts import load_training_artifacts
from .config import DEFAULT_ARTIFACT_DIR
from .inference import predict_prepared_data
from .logging_utils import log_step
from .preprocessing import build_modeling_frame, transform_sales_data


def _top_variant_rows(
    weekly_sales: pd.DataFrame,
    store: str,
    focus_row: pd.Series,
    target_column: str,
) -> pd.DataFrame:
    same_store = weekly_sales[weekly_sales["store"] == store].copy()
    same_sub_dept = same_store
    if "sub_dept" in same_store.columns and pd.notna(focus_row.get("sub_dept")):
        same_sub_dept = same_store[same_store["sub_dept"] == focus_row["sub_dept"]]
    if same_sub_dept.empty:
        same_sub_dept = same_store

    candidate_dimensions = [
        column for column in ("style", "color", "size") if column in same_sub_dept.columns
    ]
    if not candidate_dimensions:
        return pd.DataFrame()

    aggregation = {target_column: "mean"}
    if "qty" in same_sub_dept.columns:
        aggregation["qty"] = "mean"

    ranked = (
        same_sub_dept.groupby(candidate_dimensions, dropna=False)
        .agg(aggregation)
        .reset_index()
        .sort_values(target_column, ascending=False)
        .head(5)
    )
    return ranked


def recommend_sales_actions(
    dataframe: pd.DataFrame,
    artifact_dir: str = DEFAULT_ARTIFACT_DIR,
    store: str | None = None,
    target_increase_pct: float = 0.20,
    max_recommendations: int = 5,
    logger: logging.Logger | None = None,
) -> dict[str, Any]:
    booster, preprocessor, metadata = load_training_artifacts(artifact_dir)
    _, weekly_sales, target_column, _, _ = transform_sales_data(
        dataframe=dataframe,
        target_column=metadata["target_column"],
        date_column=metadata["date_column"],
        logger=logger,
    )
    features, _, _ = build_modeling_frame(weekly_sales, target_column)
    scored = weekly_sales.copy()
    scored["predicted_sales"] = predict_prepared_data(features, booster, preprocessor, metadata)

    if store is None:
        store_totals = (
            scored.groupby("store", dropna=False)["predicted_sales"].sum().sort_values(ascending=False)
        )
        if store_totals.empty:
            raise ValueError("No store data is available for recommendation generation.")
        store = str(store_totals.index[0])
    log_step(logger, "recommend_sales_actions:selected_store", store=store)

    store_rows = scored[scored["store"] == store].copy()
    if store_rows.empty:
        raise ValueError(f"Store '{store}' was not found in the prepared sales data.")

    latest_week = store_rows["week_start"].max()
    latest_rows = store_rows[store_rows["week_start"] == latest_week].copy()
    latest_features, _, _ = build_modeling_frame(latest_rows, target_column)
    latest_rows["baseline_prediction"] = predict_prepared_data(
        latest_features, booster, preprocessor, metadata
    )

    baseline_store_sales = float(latest_rows["baseline_prediction"].sum())
    target_store_sales = baseline_store_sales * (1 + target_increase_pct)
    sales_gap = target_store_sales - baseline_store_sales

    candidate_actions: list[dict[str, Any]] = []
    qty_increase_options = (1.10, 1.20, 1.30, 1.50)

    for _, row in latest_rows.iterrows():
        row_frame = pd.DataFrame([row]).copy()
        base_prediction = float(row["baseline_prediction"])

        if "qty" in row_frame.columns and pd.notna(row_frame.at[row_frame.index[0], "qty"]):
            current_qty = float(row_frame.at[row_frame.index[0], "qty"])
            for multiplier in qty_increase_options:
                scenario = row_frame.copy()
                scenario.at[scenario.index[0], "qty"] = max(current_qty * multiplier, current_qty + 1)
                scenario.at[scenario.index[0], "previous_week_sales"] = row.get("previous_week_sales", 0)
                scenario_features, _, _ = build_modeling_frame(scenario, target_column)
                prediction = float(
                    predict_prepared_data(scenario_features, booster, preprocessor, metadata)[0]
                )
                uplift = prediction - base_prediction
                if uplift <= 0:
                    continue
                candidate_actions.append(
                    {
                        "action_type": "increase_quantity",
                        "store": store,
                        "week_start": latest_week.strftime("%Y-%m-%d"),
                        "department": row.get("department"),
                        "sub_dept": row.get("sub_dept"),
                        "style": row.get("style"),
                        "color": row.get("color"),
                        "size": row.get("size"),
                        "current_qty": round(current_qty, 2),
                        "recommended_qty": round(float(scenario.at[scenario.index[0], "qty"]), 2),
                        "baseline_sales": round(base_prediction, 2),
                        "predicted_sales_after_change": round(prediction, 2),
                        "incremental_sales": round(uplift, 2),
                        "message": (
                            f"Increase quantity for style {row.get('style')} in color {row.get('color')} "
                            f"at store {store} from {round(current_qty, 2)} to "
                            f"{round(float(scenario.at[scenario.index[0], 'qty']), 2)}."
                        ),
                    }
                )

        variant_rows = _top_variant_rows(
            weekly_sales=weekly_sales,
            store=store,
            focus_row=row,
            target_column=target_column,
        )
        for _, variant in variant_rows.iterrows():
            scenario = row_frame.copy()
            for column in ("style", "color", "size"):
                if column in scenario.columns and column in variant.index:
                    scenario.at[scenario.index[0], column] = variant[column]
            if "qty" in scenario.columns and "qty" in variant.index and pd.notna(variant["qty"]):
                current_scenario_qty = scenario.at[scenario.index[0], "qty"]
                scenario.at[scenario.index[0], "qty"] = max(
                    float(current_scenario_qty) if pd.notna(current_scenario_qty) else 0.0,
                    float(variant["qty"]),
                )

            scenario_features, _, _ = build_modeling_frame(scenario, target_column)
            prediction = float(
                predict_prepared_data(scenario_features, booster, preprocessor, metadata)[0]
            )
            uplift = prediction - base_prediction
            if uplift <= 0:
                continue

            candidate_actions.append(
                {
                    "action_type": "assortment_shift",
                    "store": store,
                    "week_start": latest_week.strftime("%Y-%m-%d"),
                    "department": row.get("department"),
                    "sub_dept": row.get("sub_dept"),
                    "style": variant.get("style", row.get("style")),
                    "color": variant.get("color", row.get("color")),
                    "size": variant.get("size", row.get("size")),
                    "current_qty": round(float(row.get("qty", 0) or 0), 2),
                    "recommended_qty": round(float(scenario.at[scenario.index[0], "qty"]), 2)
                    if "qty" in scenario.columns and pd.notna(scenario.at[scenario.index[0], "qty"])
                    else None,
                    "baseline_sales": round(base_prediction, 2),
                    "predicted_sales_after_change": round(prediction, 2),
                    "incremental_sales": round(uplift, 2),
                    "message": (
                        f"Shift assortment toward style {variant.get('style', row.get('style'))} "
                        f"and color {variant.get('color', row.get('color'))} for store {store}. "
                        f"This combination historically performs better for the same store segment."
                    ),
                }
            )

    ranked_actions = sorted(
        candidate_actions,
        key=lambda action: action["incremental_sales"],
        reverse=True,
    )

    recommendations: list[dict[str, Any]] = []
    cumulative_uplift = 0.0
    seen_keys: set[tuple[Any, ...]] = set()
    for action in ranked_actions:
        identity = (
            action["action_type"],
            action.get("style"),
            action.get("color"),
            action.get("size"),
            action.get("recommended_qty"),
        )
        if identity in seen_keys:
            continue
        seen_keys.add(identity)
        recommendations.append(action)
        cumulative_uplift += float(action["incremental_sales"])
        if cumulative_uplift >= sales_gap or len(recommendations) >= max_recommendations:
            break

    return {
        "store": store,
        "latest_week": latest_week.strftime("%Y-%m-%d"),
        "current_predicted_sales": round(baseline_store_sales, 2),
        "target_sales": round(target_store_sales, 2),
        "target_increase_pct": round(target_increase_pct * 100, 2),
        "expected_incremental_sales": round(cumulative_uplift, 2),
        "target_gap_closed_pct": round((cumulative_uplift / sales_gap) * 100, 2)
        if sales_gap > 0
        else 100.0,
        "recommendations": recommendations,
    }
