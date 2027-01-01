"""Model factory and class imbalance calculation for ArthNirikshan AI Phase 3."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier

from config import RANDOM_STATE

CANDIDATE_MODEL_NAMES = [
    "logistic_regression",
    "random_forest",
    "xgboost",
    "lightgbm",
]


def compute_scale_pos_weight(y_train: pd.Series | np.ndarray) -> float:
    """Compute negative-to-positive class ratio from training labels only."""
    y_arr = np.asarray(y_train)
    pos = int((y_arr == 1).sum())
    neg = int((y_arr == 0).sum())
    if pos == 0:
        return 1.0
    return float(neg / pos)


def get_default_model_params(
    model_name: str,
    scale_pos_weight: float = 1.0,
    random_state: int = RANDOM_STATE,
) -> dict[str, Any]:
    """Return practical baseline hyperparameters for each candidate model."""
    if model_name == "logistic_regression":
        return {
            "C": 1.0,
            "max_iter": 1000,
            "solver": "lbfgs",
            "class_weight": "balanced",
            "random_state": random_state,
        }
    if model_name == "random_forest":
        return {
            "n_estimators": 120,
            "max_depth": 12,
            "min_samples_split": 10,
            "min_samples_leaf": 5,
            "max_samples": 0.7,
            "class_weight": "balanced_subsample",
            "random_state": random_state,
            "n_jobs": -1,
        }
    if model_name == "xgboost":
        return {
            "objective": "binary:logistic",
            "eval_metric": "aucpr",
            "tree_method": "hist",
            "scale_pos_weight": scale_pos_weight,
            "learning_rate": 0.05,
            "max_depth": 5,
            "n_estimators": 400,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "reg_alpha": 0.1,
            "reg_lambda": 1.0,
            "random_state": random_state,
            "n_jobs": -1,
        }
    if model_name == "lightgbm":
        return {
            "objective": "binary",
            "metric": "average_precision",
            "scale_pos_weight": scale_pos_weight,
            "num_leaves": 31,
            "learning_rate": 0.05,
            "n_estimators": 500,
            "max_depth": 7,
            "subsample": 0.8,
            "subsample_freq": 1,
            "colsample_bytree": 0.8,
            "reg_alpha": 0.1,
            "reg_lambda": 1.0,
            "random_state": random_state,
            "n_jobs": -1,
            "verbose": -1,
        }
    raise ValueError(f"Unsupported model name: {model_name}")


def create_model(
    model_name: str,
    params: dict[str, Any] | None = None,
    scale_pos_weight: float = 1.0,
    random_state: int = RANDOM_STATE,
    early_stopping_rounds: int | None = None,
) -> Any:
    """Instantiate a candidate classifier with merged default + custom parameters."""
    cfg = get_default_model_params(
        model_name, scale_pos_weight=scale_pos_weight, random_state=random_state
    )
    if params:
        cfg.update(params)

    if model_name == "logistic_regression":
        return LogisticRegression(**cfg)
    if model_name == "random_forest":
        return RandomForestClassifier(**cfg)
    if model_name == "xgboost":
        if early_stopping_rounds is not None:
            cfg["early_stopping_rounds"] = early_stopping_rounds
        return XGBClassifier(**cfg)
    if model_name == "lightgbm":
        return LGBMClassifier(**cfg)
    raise ValueError(f"Unsupported model name: {model_name}")
