"""Model serialization and versioned registry for ArthNirikshan AI Phase 3."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
from sklearn.pipeline import Pipeline

from config import (
    MODELS_BEST_DIR,
    MODELS_CANDIDATES_DIR,
    MODELS_METADATA_DIR,
    MODELS_PREPROCESSORS_DIR,
)

logger = logging.getLogger("arthnirikshan.modeling.registry")


def save_candidate_model(model: Any, model_name: str, candidates_dir: Path | None = None) -> Path:
    """Save a candidate model artifact to models/candidates/."""
    target_dir = candidates_dir or MODELS_CANDIDATES_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / f"{model_name}.joblib"
    joblib.dump(model, path)
    logger.info("Saved candidate model: %s", path)
    return path


def save_best_model_bundle(
    preprocessor: Pipeline,
    model: Any,
    model_name: str,
    feature_names: list[str],
    threshold_config: dict[str, Any],
    model_metadata: dict[str, Any],
    training_config: dict[str, Any],
    best_dir: Path | None = None,
    preprocessors_dir: Path | None = None,
    metadata_dir: Path | None = None,
) -> dict[str, Path]:
    """Save end-to-end Pipeline, preprocessor, metadata, feature names, and version history."""
    b_dir = best_dir or MODELS_BEST_DIR
    p_dir = preprocessors_dir or MODELS_PREPROCESSORS_DIR
    m_dir = metadata_dir or MODELS_METADATA_DIR

    b_dir.mkdir(parents=True, exist_ok=True)
    p_dir.mkdir(parents=True, exist_ok=True)
    m_dir.mkdir(parents=True, exist_ok=True)

    # Save fitted preprocessor separately
    prep_path = p_dir / "fitted_preprocessor.joblib"
    joblib.dump(preprocessor, prep_path)

    # Save end-to-end inference Pipeline (preprocessor + final model)
    full_pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("classifier", model)])
    best_model_path = b_dir / "best_model.joblib"
    joblib.dump(full_pipeline, best_model_path)

    # Version history (preserve previous versions)
    versions_path = m_dir / "model_versions.json"
    history: list[dict[str, Any]] = []
    if versions_path.exists():
        with open(versions_path, encoding="utf-8") as f:
            history = json.load(f)

    version_id = f"v{len(history) + 1}.0.0"
    timestamp = datetime.now(timezone.utc).isoformat()

    enriched_meta = {
        "model_version": version_id,
        "saved_at_utc": timestamp,
        "model_name": model_name,
        **model_metadata,
    }

    history.append(enriched_meta)
    with open(versions_path, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    with open(b_dir / "model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(enriched_meta, f, indent=2)

    with open(b_dir / "feature_names.json", "w", encoding="utf-8") as f:
        json.dump({"input_features": feature_names}, f, indent=2)

    with open(b_dir / "threshold_config.json", "w", encoding="utf-8") as f:
        json.dump(threshold_config, f, indent=2)

    with open(m_dir / "training_config.json", "w", encoding="utf-8") as f:
        json.dump(training_config, f, indent=2)

    logger.info("Saved best model bundle (%s, %s) to %s", model_name, version_id, b_dir)
    return {
        "best_model": best_model_path,
        "preprocessor": prep_path,
        "model_metadata": b_dir / "model_metadata.json",
        "versions": versions_path,
    }
