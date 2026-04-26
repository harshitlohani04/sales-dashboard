from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from models.sales_predictor import (
    recommendations_from_csv,
    run_data_quality_checks,
    score_sales_dataframe,
    train_from_csv,
    training_summary,
)
from models.sales_predictor.logging_utils import get_pipeline_logger


def run_training(
    csv_path: str | Path,
    artifact_dir: str = "model_artifacts",
    target_column: str | None = None,
    date_column: str | None = None,
    enable_logging: bool = True,
) -> dict[str, Any]:
    logger = get_pipeline_logger(log_file=Path(artifact_dir) / "pipeline.log") if enable_logging else None
    artifacts = train_from_csv(
        csv_path=csv_path,
        artifact_dir=artifact_dir,
        target_column=target_column,
        date_column=date_column,
        logger=logger,
    )
    return training_summary(artifacts)


def run_scoring(
    csv_path: str | Path,
    artifact_dir: str = "model_artifacts",
    target_column: str | None = None,
    date_column: str | None = None,
    output_path: str | Path | None = None,
    enable_logging: bool = True,
) -> pd.DataFrame:
    logger = get_pipeline_logger(log_file=Path(artifact_dir) / "pipeline.log") if enable_logging else None
    dataframe = pd.read_csv(csv_path)
    scored = score_sales_dataframe(
        dataframe=dataframe,
        artifact_dir=artifact_dir,
        target_column=target_column,
        date_column=date_column,
        logger=logger,
    )
    if output_path is not None:
        scored.to_csv(output_path, index=False)
    return scored


def run_recommendations(
    csv_path: str | Path,
    artifact_dir: str = "model_artifacts",
    store: str | None = None,
    target_increase_pct: float = 0.20,
    max_recommendations: int = 5,
    enable_logging: bool = True,
) -> dict[str, Any]:
    logger = get_pipeline_logger(log_file=Path(artifact_dir) / "pipeline.log") if enable_logging else None
    return recommendations_from_csv(
        csv_path=csv_path,
        artifact_dir=artifact_dir,
        store=store,
        target_increase_pct=target_increase_pct,
        max_recommendations=max_recommendations,
        logger=logger,
    )


def run_quality_checks(
    csv_path: str | Path,
    artifact_dir: str = "model_artifacts",
    target_column: str | None = None,
    date_column: str | None = None,
    enable_logging: bool = True,
) -> dict[str, Any]:
    logger = get_pipeline_logger(log_file=Path(artifact_dir) / "pipeline.log") if enable_logging else None
    return run_data_quality_checks(
        csv_path=csv_path,
        artifact_dir=artifact_dir,
        target_column=target_column,
        date_column=date_column,
        logger=logger,
    )


def run_workflow(
    task: str,
    csv_path: str | Path,
    artifact_dir: str = "model_artifacts",
    target_column: str | None = None,
    date_column: str | None = None,
    output_path: str | Path | None = None,
    store: str | None = None,
    target_increase_pct: float = 0.20,
    max_recommendations: int = 5,
    enable_logging: bool = True,
) -> Any:
    if task == "quality":
        return run_quality_checks(
            csv_path=csv_path,
            artifact_dir=artifact_dir,
            target_column=target_column,
            date_column=date_column,
            enable_logging=enable_logging,
        )
    if task == "train":
        return run_training(
            csv_path=csv_path,
            artifact_dir=artifact_dir,
            target_column=target_column,
            date_column=date_column,
            enable_logging=enable_logging,
        )
    if task == "score":
        return run_scoring(
            csv_path=csv_path,
            artifact_dir=artifact_dir,
            target_column=target_column,
            date_column=date_column,
            output_path=output_path,
            enable_logging=enable_logging,
        )
    if task == "recommend":
        return run_recommendations(
            csv_path=csv_path,
            artifact_dir=artifact_dir,
            store=store,
            target_increase_pct=target_increase_pct,
            max_recommendations=max_recommendations,
            enable_logging=enable_logging,
        )
    raise ValueError("task must be one of: 'quality', 'train', 'score', or 'recommend'")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Train, score, and debug the sales XGBoost predictor pipeline."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    train_parser = subparsers.add_parser("train", help="Train the model and persist artifacts.")
    train_parser.add_argument("--csv", required=True, help="Path to the sales CSV file.")
    train_parser.add_argument("--artifact-dir", default="model_artifacts")
    train_parser.add_argument("--target-column")
    train_parser.add_argument("--date-column")

    quality_parser = subparsers.add_parser(
        "quality", help="Run raw and transformed data quality checks."
    )
    quality_parser.add_argument("--csv", required=True, help="Path to the sales CSV file.")
    quality_parser.add_argument("--artifact-dir", default="model_artifacts")
    quality_parser.add_argument("--target-column")
    quality_parser.add_argument("--date-column")

    score_parser = subparsers.add_parser("score", help="Score a CSV using existing model artifacts.")
    score_parser.add_argument("--csv", required=True, help="Path to the sales CSV file.")
    score_parser.add_argument("--artifact-dir", default="model_artifacts")
    score_parser.add_argument("--target-column")
    score_parser.add_argument("--date-column")
    score_parser.add_argument("--output", help="Optional path to save the scored dataframe as CSV.")
    score_parser.add_argument("--head", type=int, default=10, help="Rows to print to the console.")

    recommend_parser = subparsers.add_parser(
        "recommend", help="Generate store-level sales recommendations."
    )
    recommend_parser.add_argument("--csv", required=True, help="Path to the sales CSV file.")
    recommend_parser.add_argument("--artifact-dir", default="model_artifacts")
    recommend_parser.add_argument("--store", help="Store to generate recommendations for.")
    recommend_parser.add_argument("--target-increase-pct", type=float, default=0.20)
    recommend_parser.add_argument("--max-recommendations", type=int, default=5)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "quality":
        report = run_quality_checks(
            csv_path=args.csv,
            artifact_dir=args.artifact_dir,
            target_column=args.target_column,
            date_column=args.date_column,
        )
        print(json.dumps(report, indent=2))
        return

    if args.command == "train":
        result = run_training(
            csv_path=args.csv,
            artifact_dir=args.artifact_dir,
            target_column=args.target_column,
            date_column=args.date_column,
        )
        print(json.dumps(result, indent=2))
        return

    if args.command == "score":
        scored = run_scoring(
            csv_path=args.csv,
            artifact_dir=args.artifact_dir,
            target_column=args.target_column,
            date_column=args.date_column,
            output_path=args.output,
        )
        if args.output:
            print(f"Saved scored data to {Path(args.output).resolve()}")
        print(scored.head(args.head).to_string(index=False))
        return

    if args.command == "recommend":
        recommendations = run_recommendations(
            csv_path=args.csv,
            artifact_dir=args.artifact_dir,
            store=args.store,
            target_increase_pct=args.target_increase_pct,
            max_recommendations=args.max_recommendations,
        )
        print(json.dumps(recommendations, indent=2))
        return

    parser.error(f"Unsupported command: {args.command}")


if __name__ == "__main__":
    main()
