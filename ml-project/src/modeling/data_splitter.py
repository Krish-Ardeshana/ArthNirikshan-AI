"""Stratified train-validation splitting for ArthNirikshan AI Phase 3."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import pandas as pd
from sklearn.model_selection import train_test_split

from config import RANDOM_STATE, VALIDATION_SPLIT_RATIO

logger = logging.getLogger("arthnirikshan.modeling.data_splitter")


@dataclass
class SplitData:
    """Container for stratified train and validation splits plus metadata."""

    X_train: pd.DataFrame
    X_val: pd.DataFrame
    y_train: pd.Series
    y_val: pd.Series
    metadata: dict[str, Any]


def create_stratified_split(
    X: pd.DataFrame,
    y: pd.Series,
    val_size: float = VALIDATION_SPLIT_RATIO,
    random_state: int = RANDOM_STATE,
) -> SplitData:
    """Perform stratified train/validation split preserving class proportions."""
    X_tr, X_val, y_tr, y_val = train_test_split(
        X,
        y,
        test_size=val_size,
        stratify=y,
        random_state=random_state,
    )

    tr_counts = y_tr.value_counts().to_dict()
    val_counts = y_val.value_counts().to_dict()

    metadata = {
        "total_samples": int(len(X)),
        "train_samples": int(len(X_tr)),
        "val_samples": int(len(X_val)),
        "val_size_ratio": float(val_size),
        "random_state": int(random_state),
        "train_class_0_count": int(tr_counts.get(0, 0)),
        "train_class_1_count": int(tr_counts.get(1, 0)),
        "train_positive_rate": round(float(y_tr.mean()), 6),
        "val_class_0_count": int(val_counts.get(0, 0)),
        "val_class_1_count": int(val_counts.get(1, 0)),
        "val_positive_rate": round(float(y_val.mean()), 6),
    }

    logger.info(
        "Stratified split created: train=%d (pos=%.4f%%), val=%d (pos=%.4f%%)",
        metadata["train_samples"],
        metadata["train_positive_rate"] * 100,
        metadata["val_samples"],
        metadata["val_positive_rate"] * 100,
    )

    return SplitData(X_train=X_tr, X_val=X_val, y_train=y_tr, y_val=y_val, metadata=metadata)
