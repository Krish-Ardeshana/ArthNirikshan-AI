"""Model training orchestration for ArthNirikshan AI Phase 3."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd

from config import RANDOM_STATE
from modeling.model_factory import compute_scale_pos_weight, create_model

logger = logging.getLogger("arthnirikshan.modeling.train")


@dataclass
class TrainedModelResult:
    """Trained candidate model with timing, imbalance strategy, and validation probabilities."""

    model_name: str
    model: Any
    imbalance_strategy: str
    params: dict[str, Any]
    val_probabilities: np.ndarray
    train_duration_sec: float
    predict_duration_sec: float
    uses_scaled_features: bool


def fit_single_model(
    model_name: str,
    X_train_proc: Any,
    y_train: pd.Series | np.ndarray,
    X_val_proc: Any | None = None,
    y_val: pd.Series | np.ndarray | None = None,
    custom_params: dict[str, Any] | None = None,
    random_state: int = RANDOM_STATE,
    use_early_stopping: bool = True,
) -> TrainedModelResult:
    """Fit a single candidate model on preprocessed training data and score validation data."""
    scale_pos_weight = compute_scale_pos_weight(y_train)
    early_stop = 30 if (use_early_stopping and X_val_proc is not None and model_name == "xgboost") else None

    model = create_model(
        model_name=model_name,
        params=custom_params,
        scale_pos_weight=scale_pos_weight,
        random_state=random_state,
        early_stopping_rounds=early_stop,
    )

    if model_name == "logistic_regression":
        cw = model.get_params().get("class_weight")
        imbalance_strategy = f"class_weight={cw}"
        uses_scaled = True
    elif model_name == "random_forest":
        cw = model.get_params().get("class_weight")
        imbalance_strategy = f"class_weight={cw}"
        uses_scaled = False
    else:
        spw = model.get_params().get("scale_pos_weight", 1.0)
        imbalance_strategy = f"scale_pos_weight={spw:.2f}"
        uses_scaled = False

    logger.info("Training %s (%s)...", model_name, imbalance_strategy)
    t0 = time.perf_counter()

    if model_name == "xgboost" and use_early_stopping and X_val_proc is not None and y_val is not None:
        model.fit(X_train_proc, y_train, eval_set=[(X_val_proc, y_val)], verbose=False)
    elif model_name == "lightgbm" and use_early_stopping and X_val_proc is not None and y_val is not None:
        model.fit(
            X_train_proc,
            y_train,
            eval_set=[(X_val_proc, y_val)],
            callbacks=[lgb.early_stopping(30, verbose=False)],
        )
    else:
        model.fit(X_train_proc, y_train)

    train_duration = round(time.perf_counter() - t0, 2)

    val_probs = np.array([])
    pred_duration = 0.0
    if X_val_proc is not None:
        t1 = time.perf_counter()
        val_probs = model.predict_proba(X_val_proc)[:, 1]
        pred_duration = round(time.perf_counter() - t1, 3)

    logger.info(
        "Finished %s in %.2fs (predict: %.3fs)",
        model_name,
        train_duration,
        pred_duration,
    )

    return TrainedModelResult(
        model_name=model_name,
        model=model,
        imbalance_strategy=imbalance_strategy,
        params=model.get_params(),
        val_probabilities=val_probs,
        train_duration_sec=train_duration,
        predict_duration_sec=pred_duration,
        uses_scaled_features=uses_scaled,
    )
