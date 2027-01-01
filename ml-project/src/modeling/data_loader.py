"""Data loader for ArthNirikshan AI Phase 3 modeling."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from config import ID_COL, PROCESSED_FILES, TARGET_COL
from utils.memory_optimizer import get_memory_usage_mb

logger = logging.getLogger("arthnirikshan.modeling.data_loader")


@dataclass
class LoadedModelingData:
    """Container for loaded training and testing features, target, IDs, and audit metadata."""

    X_train: pd.DataFrame
    y_train: pd.Series
    train_ids: pd.Series
    X_test: pd.DataFrame
    test_ids: pd.Series
    numeric_cols: list[str]
    categorical_cols: list[str]
    metadata: dict[str, Any]


def load_modeling_data(
    train_path: Path | None = None,
    test_path: Path | None = None,
) -> LoadedModelingData:
    """Load Phase 2 Parquet datasets, separate TARGET and SK_ID_CURR, and validate schemas."""
    tr_path = train_path or PROCESSED_FILES["train_final"]
    te_path = test_path or PROCESSED_FILES["test_final"]

    if not tr_path.exists():
        raise FileNotFoundError(f"Processed train Parquet not found: {tr_path}")
    if not te_path.exists():
        raise FileNotFoundError(f"Processed test Parquet not found: {te_path}")

    logger.info("Loading train_final from %s", tr_path)
    train_df = pd.read_parquet(tr_path, engine="pyarrow")
    logger.info("Loading test_final from %s", te_path)
    test_df = pd.read_parquet(te_path, engine="pyarrow")

    if TARGET_COL not in train_df.columns:
        raise ValueError(f"Training data missing '{TARGET_COL}' column.")
    if ID_COL not in train_df.columns or ID_COL not in test_df.columns:
        raise ValueError(f"Missing '{ID_COL}' identifier column.")
    if TARGET_COL in test_df.columns:
        raise ValueError(f"Test data must NOT contain '{TARGET_COL}'.")

    y_train = train_df[TARGET_COL].astype(np.int8)
    train_ids = train_df[ID_COL].copy()
    test_ids = test_df[ID_COL].copy()

    # Drop identifier and target from model input features
    X_train = train_df.drop(columns=[TARGET_COL, ID_COL])
    X_test = test_df.drop(columns=[ID_COL])

    if list(X_train.columns) != list(X_test.columns):
        raise ValueError("Feature mismatch between X_train and X_test.")

    numeric_cols = X_train.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = [c for c in X_train.columns if c not in numeric_cols]

    # Check infinite values
    inf_train = int(np.isinf(X_train[numeric_cols].to_numpy()).sum()) if numeric_cols else 0
    inf_test = int(np.isinf(X_test[numeric_cols].to_numpy()).sum()) if numeric_cols else 0
    if inf_train > 0 or inf_test > 0:
        logger.warning("Detected infinite values: train=%d, test=%d", inf_train, inf_test)

    train_missing_cols = int((X_train.isna().sum() > 0).sum())
    test_missing_cols = int((X_test.isna().sum() > 0).sum())

    metadata = {
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "num_features": int(X_train.shape[1]),
        "num_numeric_features": len(numeric_cols),
        "num_categorical_features": len(categorical_cols),
        "train_columns_with_missing": train_missing_cols,
        "test_columns_with_missing": test_missing_cols,
        "infinite_values_train": inf_train,
        "infinite_values_test": inf_test,
        "X_train_memory_mb": round(get_memory_usage_mb(X_train), 2),
        "X_test_memory_mb": round(get_memory_usage_mb(X_test), 2),
    }
    logger.info(
        "Loaded modeling data: X_train=%s (%.2f MB), X_test=%s (%.2f MB), num=%d, cat=%d",
        X_train.shape,
        metadata["X_train_memory_mb"],
        X_test.shape,
        metadata["X_test_memory_mb"],
        len(numeric_cols),
        len(categorical_cols),
    )

    return LoadedModelingData(
        X_train=X_train,
        y_train=y_train,
        train_ids=train_ids,
        X_test=X_test,
        test_ids=test_ids,
        numeric_cols=numeric_cols,
        categorical_cols=categorical_cols,
        metadata=metadata,
    )
