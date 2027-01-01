"""Leakage-safe probability calibration and reliability evaluation for ArthNirikshan AI."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.metrics import brier_score_loss, log_loss

logger = logging.getLogger("arthnirikshan.modeling.calibration")


def _clone_without_early_stopping(estimator: Any) -> Any:
    """Clone an estimator and disable early_stopping_rounds so CV calibration fits cleanly."""
    cloned = clone(estimator)
    params = cloned.get_params()
    if "early_stopping_rounds" in params and params["early_stopping_rounds"] is not None:
        cloned.set_params(early_stopping_rounds=None)
    return cloned


def evaluate_probability_calibration(
    base_estimator: Any,
    X_train_proc: Any,
    y_train: pd.Series | np.ndarray,
    X_val_proc: Any,
    y_val: pd.Series | np.ndarray,
    uncalibrated_val_probs: np.ndarray,
    output_figure_path: Path,
    model_name: str,
) -> dict[str, Any]:
    """Compare uncalibrated vs sigmoid vs isotonic calibration fitted strictly on training data."""
    y_val_arr = np.asarray(y_val, dtype=int)
    uncal_probs = np.clip(np.asarray(uncalibrated_val_probs, dtype=float), 1e-15, 1.0 - 1e-15)

    results: dict[str, Any] = {
        "model_name": model_name,
        "original": {
            "brier_score": round(float(brier_score_loss(y_val_arr, uncal_probs)), 6),
            "log_loss": round(float(log_loss(y_val_arr, uncal_probs)), 6),
        },
        "calibrated_models": {},
    }

    curve_data: dict[str, np.ndarray] = {"Original": uncal_probs}

    for method in ["sigmoid", "isotonic"]:
        logger.info("Fitting %s calibration (3-fold CV on training split only)...", method)
        clean_est = _clone_without_early_stopping(base_estimator)
        cal_clf = CalibratedClassifierCV(estimator=clean_est, method=method, cv=3)
        cal_clf.fit(X_train_proc, y_train)
        cal_probs = np.clip(cal_clf.predict_proba(X_val_proc)[:, 1], 1e-15, 1.0 - 1e-15)

        results[method] = {
            "brier_score": round(float(brier_score_loss(y_val_arr, cal_probs)), 6),
            "log_loss": round(float(log_loss(y_val_arr, cal_probs)), 6),
        }
        results["calibrated_models"][method] = cal_clf
        curve_data[method.capitalize()] = cal_probs

    # Select best calibration method by validation Brier score
    candidates_scores = {
        "original": results["original"]["brier_score"],
        "sigmoid": results["sigmoid"]["brier_score"],
        "isotonic": results["isotonic"]["brier_score"],
    }
    best_method = min(candidates_scores, key=candidates_scores.get)
    results["recommended_calibration"] = best_method

    # Plot reliability diagram
    output_figure_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 6))
    ax.plot([0, 1], [0, 1], "k--", label="Perfectly Calibrated")
    for label, probs in curve_data.items():
        prob_true, prob_pred = calibration_curve(y_val_arr, probs, n_bins=10, strategy="quantile")
        brier = brier_score_loss(y_val_arr, probs)
        ax.plot(prob_pred, prob_true, marker="o", linewidth=2, label=f"{label} (Brier={brier:.4f})")

    ax.set_title(f"Reliability Diagram / Calibration Curves ({model_name})", fontsize=11, fontweight="bold")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Fraction of Positives (Observed Default Rate)")
    ax.legend(loc="upper left")
    plt.tight_layout()
    plt.savefig(output_figure_path, dpi=130)
    plt.close(fig)

    return results
