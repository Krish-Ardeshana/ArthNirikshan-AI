"""Model evaluation metrics and diagnostic plots for ArthNirikshan AI Phase 3."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

from config import DEFAULT_THRESHOLD

logger = logging.getLogger("arthnirikshan.modeling.evaluate")


def compute_classification_metrics(
    y_true: pd.Series | np.ndarray,
    y_prob: np.ndarray,
    threshold: float = DEFAULT_THRESHOLD,
) -> dict[str, Any]:
    """Compute all 10 required binary classification and probability metrics."""
    y_arr = np.asarray(y_true, dtype=int)
    probs = np.clip(np.asarray(y_prob, dtype=float), 1e-15, 1.0 - 1e-15)
    y_pred = (probs >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(y_arr, y_pred, labels=[0, 1]).ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0

    return {
        "threshold": float(threshold),
        "roc_auc": round(float(roc_auc_score(y_arr, probs)), 6),
        "pr_auc": round(float(average_precision_score(y_arr, probs)), 6),
        "precision": round(float(precision_score(y_arr, y_pred, zero_division=0)), 6),
        "recall": round(float(recall_score(y_arr, y_pred, zero_division=0)), 6),
        "f1_score": round(float(f1_score(y_arr, y_pred, zero_division=0)), 6),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_arr, y_pred)), 6),
        "specificity": round(specificity, 6),
        "log_loss": round(float(log_loss(y_arr, probs)), 6),
        "brier_score": round(float(brier_score_loss(y_arr, probs)), 6),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def plot_evaluation_curves(
    y_true: pd.Series | np.ndarray,
    model_probs: dict[str, np.ndarray],
    figures_dir: Path,
    threshold: float = DEFAULT_THRESHOLD,
) -> None:
    """Generate ROC curves, Precision-Recall curves, and Confusion Matrices."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    y_arr = np.asarray(y_true, dtype=int)

    # 1. ROC Curves
    fig, ax = plt.subplots(figsize=(8, 6))
    for name, probs in model_probs.items():
        fpr, tpr, _ = roc_curve(y_arr, probs)
        auc_val = roc_auc_score(y_arr, probs)
        ax.plot(fpr, tpr, linewidth=2, label=f"{name} (ROC-AUC = {auc_val:.4f})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.6, label="Random Baseline")
    ax.set_title("Validation ROC Curves (Candidate Models)", fontsize=12, fontweight="bold")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate (Recall)")
    ax.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(figures_dir / "roc_curves.png", dpi=130)
    plt.close(fig)

    # 2. Precision-Recall Curves
    fig, ax = plt.subplots(figsize=(8, 6))
    baseline_prevalence = float(y_arr.mean())
    for name, probs in model_probs.items():
        prec, rec, _ = precision_recall_curve(y_arr, probs)
        ap_val = average_precision_score(y_arr, probs)
        ax.plot(rec, prec, linewidth=2, label=f"{name} (PR-AUC = {ap_val:.4f})")
    ax.axhline(baseline_prevalence, color="k", linestyle="--", alpha=0.6, label=f"No-Skill ({baseline_prevalence:.3f})")
    ax.set_title("Validation Precision-Recall Curves (Primary Selection Metric)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.legend(loc="upper right")
    plt.tight_layout()
    plt.savefig(figures_dir / "precision_recall_curves.png", dpi=130)
    plt.close(fig)

    # 3. Confusion Matrices (2x2 grid)
    n_models = len(model_probs)
    ncols = 2
    nrows = (n_models + 1) // 2
    fig, axes = plt.subplots(nrows, ncols, figsize=(10, 4.2 * nrows))
    axes_flat = np.atleast_1d(axes).ravel()
    for ax, (name, probs) in zip(axes_flat, model_probs.items()):
        cm = confusion_matrix(y_arr, (probs >= threshold).astype(int), labels=[0, 1])
        sns.heatmap(cm, annot=True, fmt=",d", cmap="Blues", cbar=False, ax=ax)
        ax.set_title(f"{name} (threshold={threshold:.2f})", fontsize=10, fontweight="bold")
        ax.set_xlabel("Predicted Label")
        ax.set_ylabel("True Label")
    for ax in axes_flat[len(model_probs):]:
        ax.axis("off")
    plt.tight_layout()
    plt.savefig(figures_dir / "confusion_matrices.png", dpi=130)
    plt.close(fig)
