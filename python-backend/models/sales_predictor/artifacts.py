from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
from sklearn.compose import ColumnTransformer

from .config import DEFAULT_ARTIFACT_DIR
from .xgboost_support import require_xgboost


def artifact_paths(artifact_dir: str | Path = DEFAULT_ARTIFACT_DIR) -> tuple[Path, Path, Path]:
    root = Path(artifact_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root / "xgboost_model.json", root / "preprocessor.joblib", root / "metadata.json"


def save_training_artifacts(
    booster,
    preprocessor: ColumnTransformer,
    metadata: dict[str, Any],
    artifact_dir: str | Path = DEFAULT_ARTIFACT_DIR,
) -> tuple[str, str, str]:
    booster_path, preprocessor_path, metadata_path = artifact_paths(artifact_dir)
    booster.save_model(booster_path)
    joblib.dump(preprocessor, preprocessor_path)
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return (
        str(booster_path.resolve()),
        str(preprocessor_path.resolve()),
        str(metadata_path.resolve()),
    )


def load_training_artifacts(
    artifact_dir: str | Path = DEFAULT_ARTIFACT_DIR,
) -> tuple[object, ColumnTransformer, dict[str, Any]]:
    xgb = require_xgboost()
    booster_path, preprocessor_path, metadata_path = artifact_paths(artifact_dir)
    if not booster_path.exists() or not preprocessor_path.exists() or not metadata_path.exists():
        raise FileNotFoundError(
            "Training artifacts were not found. Run train_and_validate_model first."
        )

    booster = xgb.Booster()
    booster.load_model(booster_path)
    preprocessor = joblib.load(preprocessor_path)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    return booster, preprocessor, metadata
