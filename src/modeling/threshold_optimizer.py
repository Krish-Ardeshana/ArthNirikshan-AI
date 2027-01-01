"""Threshold optimization for credit-risk decision making."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

from config import COST_FALSE_NEGATIVE, COST_FALSE_POSITIVE

logger = logging.getLogger("arthnirikshan.modeling.threshold")


def analyze_thresholds(
    y_true: pd.Series | np.ndarray,
    y_prob: np.ndarray,
    cost_fn: float = COST_FALSE_NEGATIVE,
    cost_fp: float = COST_FALSE_POSITIVE,
    thresholds: np.ndarray | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Evaluate classification trade-offs across thresholds 0.05..0.95."""
    y_arr = np.asarray(y_true, dtype=int)
    probs = np.asarray(y_prob, dtype=float)
    grid = thresholds if thresholds is not None else np.round(np.arange(0.05, 0.96, 0.05), 2)

    rows: list[dict[str, Any]] = []
    for thr in grid:
        y_pred = (probs >= thr).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_arr, y_pred, labels=[0, 1]).ravel()
        specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
        fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
        fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0
        expected_cost = float(fn * cost_fn + fp * cost_fp)

        rows.append({
            "threshold": float(thr),
            "precision": round(float(precision_score(y_arr, y_pred, zero_division=0)), 6),
            "recall": round(float(recall_score(y_arr, y_pred, zero_division=0)), 6),
            "f1_score": round(float(f1_score(y_arr, y_pred, zero_division=0)), 6),
            "specificity": round(specificity, 6),
            "fpr": round(fpr, 6),
            "fnr": round(fnr, 6),
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
            "expected_cost": round(expected_cost, 2),
        })

    df = pd.DataFrame(rows)
    default_row = df.loc[(df["threshold"] - 0.50).abs().idxmin()].to_dict()
    best_f1_row = df.loc[df["f1_score"].idxmax()].to_dict()

    high_recall_candidates = df[df["recall"] >= 0.70]
    if not high_recall_candidates.empty:
        high_recall_row = high_recall_candidates.loc[high_recall_candidates["f1_score"].idxmax()].to_dict()
    else:
        high_recall_row = df.loc[df["recall"].idxmax()].to_dict()

    cost_row = df.loc[df["expected_cost"].idxmin()].to_dict()

    summary = {
        "cost_assumptions": {"cost_fn": float(cost_fn), "cost_fp": float(cost_fp)},
        "default_0_50": default_row,
        "best_f1": best_f1_row,
        "high_recall": high_recall_row,
        "cost_sensitive": cost_row,
    }
    return df, summary


def plot_threshold_analysis(
    threshold_df: pd.DataFrame,
    summary: dict[str, Any],
    output_path: Path,
    model_name: str,
) -> None:
    """Save Precision/Recall/F1 and Expected Cost vs Threshold chart."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

    ax1.plot(threshold_df["threshold"], threshold_df["precision"], marker="o", label="Precision")
    ax1.plot(threshold_df["threshold"], threshold_df["recall"], marker="s", label="Recall")
    ax1.plot(threshold_df["threshold"], threshold_df["f1_score"], marker="^", label="F1-score")
    ax1.axvline(summary["best_f1"]["threshold"], color="green", linestyle="--", label=f"Best F1 ({summary['best_f1']['threshold']:.2f})")
    ax1.axvline(summary["cost_sensitive"]["threshold"], color="red", linestyle=":", label=f"Cost-Opt ({summary['cost_sensitive']['threshold']:.2f})")
    ax1.set_title(f"Threshold Trade-offs ({model_name})", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Decision Threshold")
    ax1.set_ylabel("Score")
    ax1.legend()

    ax2.plot(threshold_df["threshold"], threshold_df["expected_cost"], marker="o", color="#c53030")
    ax2.axvline(summary["cost_sensitive"]["threshold"], color="red", linestyle=":", label=f"Min Cost @ {summary['cost_sensitive']['threshold']:.2f}")
    ax2.set_title(f"Cost-Sensitive Objective (FN={summary['cost_assumptions']['cost_fn']}, FP={summary['cost_assumptions']['cost_fp']})", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Decision Threshold")
    ax2.set_ylabel("Expected Total Cost")
    ax2.legend()

    plt.tight_layout()
    plt.savefig(output_path, dpi=130)
    plt.close(fig)
