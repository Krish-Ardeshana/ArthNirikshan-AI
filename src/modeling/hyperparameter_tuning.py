"""Leakage-safe Optuna hyperparameter tuning using 3-fold StratifiedKFold on training split."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import optuna
import pandas as pd
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedKFold

from config import CV_FOLDS, OPTUNA_TRIALS, RANDOM_STATE
from modeling.model_factory import CANDIDATE_MODEL_NAMES, compute_scale_pos_weight, create_model
from modeling.preprocessing_pipeline import build_preprocessing_pipeline

optuna.logging.set_verbosity(optuna.logging.WARNING)
logger = logging.getLogger("arthnirikshan.modeling.tuning")


def _suggest_params(trial: optuna.Trial, model_name: str, scale_pos_weight: float) -> dict[str, Any]:
    if model_name == "logistic_regression":
        return {
            "C": trial.suggest_float("C", 0.01, 10.0, log=True),
            "class_weight": trial.suggest_categorical("class_weight", ["balanced", None]),
            "max_iter": 1000,
        }
    if model_name == "random_forest":
        return {
            "n_estimators": trial.suggest_int("n_estimators", 60, 120, step=20),
            "max_depth": trial.suggest_int("max_depth", 8, 13),
            "min_samples_split": trial.suggest_int("min_samples_split", 5, 25),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 2, 12),
            "max_samples": trial.suggest_float("max_samples", 0.4, 0.7),
            "class_weight": "balanced_subsample",
        }
    if model_name == "xgboost":
        return {
            "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.12, log=True),
            "max_depth": trial.suggest_int("max_depth", 3, 7),
            "n_estimators": trial.suggest_int("n_estimators", 200, 600, step=100),
            "subsample": trial.suggest_float("subsample", 0.65, 0.95),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 0.95),
            "reg_alpha": trial.suggest_float("reg_alpha", 1e-2, 5.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.1, 10.0, log=True),
            "scale_pos_weight": scale_pos_weight,
        }
    if model_name == "lightgbm":
        return {
            "num_leaves": trial.suggest_int("num_leaves", 20, 63),
            "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.12, log=True),
            "n_estimators": trial.suggest_int("n_estimators", 250, 650, step=100),
            "max_depth": trial.suggest_int("max_depth", 4, 9),
            "subsample": trial.suggest_float("subsample", 0.65, 0.95),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 0.95),
            "reg_alpha": trial.suggest_float("reg_alpha", 1e-2, 5.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.1, 10.0, log=True),
            "scale_pos_weight": scale_pos_weight,
        }
    raise ValueError(f"Unsupported model name: {model_name}")


def tune_model_cv(
    model_name: str,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    numeric_cols: list[str],
    categorical_cols: list[str],
    n_trials: int | None = None,
    n_splits: int = CV_FOLDS,
    random_state: int = RANDOM_STATE,
) -> dict[str, Any]:
    """Run Optuna study optimizing PR-AUC with fold-isolated preprocessing."""
    trials = n_trials if n_trials is not None else OPTUNA_TRIALS[model_name]
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    scale_numeric = model_name == "logistic_regression"

    # Precompute fold-transformed matrices once per fold (leakage-safe: fit only on fold train)
    fold_cache: list[tuple[Any, pd.Series, Any, pd.Series, float]] = []
    for fold_idx, (tr_idx, val_idx) in enumerate(skf.split(X_train, y_train)):
        X_f_tr, X_f_val = X_train.iloc[tr_idx], X_train.iloc[val_idx]
        y_f_tr, y_f_val = y_train.iloc[tr_idx], y_train.iloc[val_idx]
        prep = build_preprocessing_pipeline(numeric_cols, categorical_cols, scale_numeric=scale_numeric)
        X_f_tr_p = prep.fit_transform(X_f_tr)
        X_f_val_p = prep.transform(X_f_val)
        spw = compute_scale_pos_weight(y_f_tr)
        fold_cache.append((X_f_tr_p, y_f_tr, X_f_val_p, y_f_val, spw))

    def objective(trial: optuna.Trial) -> float:
        fold_scores: list[float] = []
        for step_idx, (X_f_tr_p, y_f_tr, X_f_val_p, y_f_val, spw) in enumerate(fold_cache):
            params = _suggest_params(trial, model_name, spw)
            early_stop = 25 if model_name == "xgboost" else None
            clf = create_model(
                model_name=model_name,
                params=params,
                scale_pos_weight=spw,
                random_state=random_state,
                early_stopping_rounds=early_stop,
            )
            if model_name == "xgboost":
                clf.fit(X_f_tr_p, y_f_tr, eval_set=[(X_f_val_p, y_f_val)], verbose=False)
            elif model_name == "lightgbm":
                clf.fit(
                    X_f_tr_p,
                    y_f_tr,
                    eval_set=[(X_f_val_p, y_f_val)],
                    callbacks=[lgb.early_stopping(25, verbose=False)],
                )
            else:
                clf.fit(X_f_tr_p, y_f_tr)

            preds = clf.predict_proba(X_f_val_p)[:, 1]
            score = float(average_precision_score(y_f_val, preds))
            fold_scores.append(score)
            trial.report(float(np.mean(fold_scores)), step=step_idx)
            if trial.should_prune():
                raise optuna.TrialPruned()

        return float(np.mean(fold_scores))

    t0 = time.perf_counter()
    sampler = optuna.samplers.TPESampler(seed=random_state)
    pruner = optuna.pruners.MedianPruner(n_startup_trials=3, n_warmup_steps=1)
    study = optuna.create_study(direction="maximize", sampler=sampler, pruner=pruner)
    study.optimize(objective, n_trials=trials)
    duration = round(time.perf_counter() - t0, 2)

    completed_trials = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
    best_params = dict(study.best_params)
    best_score = float(study.best_value)
    logger.info(
        "Optuna %s complete (%d/%d trials, %.2fs): best CV PR-AUC = %.4f",
        model_name,
        len(completed_trials),
        trials,
        duration,
        best_score,
    )

    return {
        "model_name": model_name,
        "n_trials_requested": trials,
        "n_trials_completed": len(completed_trials),
        "cv_folds": n_splits,
        "best_cv_pr_auc": round(best_score, 6),
        "best_params": best_params,
        "tuning_duration_sec": duration,
    }


def tune_all_models(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    numeric_cols: list[str],
    categorical_cols: list[str],
    output_path: Path,
    trials_override: dict[str, int] | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Run resumable Optuna tuning across all 4 candidate models."""
    existing: dict[str, Any] = {}
    if not force and output_path.exists():
        with open(output_path, encoding="utf-8") as f:
            existing = json.load(f)

    results = dict(existing)
    for model_name in CANDIDATE_MODEL_NAMES:
        if not force and model_name in results:
            logger.info("[RESUME] Using cached Optuna results for %s", model_name)
            continue
        n_trials = trials_override.get(model_name) if trials_override else None
        results[model_name] = tune_model_cv(
            model_name=model_name,
            X_train=X_train,
            y_train=y_train,
            numeric_cols=numeric_cols,
            categorical_cols=categorical_cols,
            n_trials=n_trials,
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)

    return results
