from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TrainingArtifacts:
    artifact_dir: str
    booster_path: str
    preprocessor_path: str
    metadata_path: str
    metrics: dict[str, float]
    target_column: str
    date_column: str
    feature_columns: list[str]
    grouping_columns: list[str]
    best_iteration: int

