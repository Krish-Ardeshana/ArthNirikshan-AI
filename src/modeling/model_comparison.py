"""Model comparison, dynamic best-model selection, and Phase 3 reporting."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

logger = logging.getLogger("arthnirikshan.modeling.comparison")


def build_comparison_table(
    metrics_rows: list[dict[str, Any]],
) -> pd.DataFrame:
    """Create sorted model comparison DataFrame ranked by PR-AUC (primary metric)."""
    df = pd.DataFrame(metrics_rows)
    df = df.sort_values(by=["pr_auc", "roc_auc"], ascending=[False, False]).reset_index(drop=True)
    return df


def select_best_model(comparison_df: pd.DataFrame) -> dict[str, Any]:
    """Select the best candidate model dynamically from actual validation PR-AUC."""
    if comparison_df.empty:
        raise ValueError("Cannot select best model from an empty comparison table.")

    winner = comparison_df.iloc[0].to_dict()
    runner_up = comparison_df.iloc[1].to_dict() if len(comparison_df) > 1 else None

    pr_gap = (
        round(float(winner["pr_auc"] - runner_up["pr_auc"]), 6)
        if runner_up is not None
        else 0.0
    )

    rationale = (
        f"Selected '{winner['model_name']}' based on highest validation PR-AUC ({winner['pr_auc']:.4f}) "
        f"and ROC-AUC ({winner['roc_auc']:.4f})."
    )
    if runner_up is not None:
        rationale += (
            f" Runner-up '{runner_up['model_name']}' achieved PR-AUC={runner_up['pr_auc']:.4f} "
            f"(gap={pr_gap:.4f})."
        )

    return {
        "best_model_name": winner["model_name"],
        "primary_metric": "pr_auc",
        "best_pr_auc": float(winner["pr_auc"]),
        "best_roc_auc": float(winner["roc_auc"]),
        "pr_auc_gap_over_runner_up": pr_gap,
        "selection_rationale": rationale,
        "winner_metrics": winner,
    }


def plot_model_comparison(comparison_df: pd.DataFrame, output_path: Path) -> None:
    """Plot PR-AUC and ROC-AUC side-by-side comparison bar chart."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_sorted = comparison_df.sort_values("pr_auc", ascending=True)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    axes[0].barh(df_sorted["model_name"], df_sorted["pr_auc"], color="#2b6cb0")
    axes[0].set_title("Validation PR-AUC (Primary Selection Metric)", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("PR-AUC / Average Precision")
    for i, val in enumerate(df_sorted["pr_auc"]):
        axes[0].text(val + 0.002, i, f"{val:.4f}", va="center", fontsize=9)
    axes[0].set_xlim(0, max(df_sorted["pr_auc"].max() * 1.18, 0.35))

    axes[1].barh(df_sorted["model_name"], df_sorted["roc_auc"], color="#2f855a")
    axes[1].set_title("Validation ROC-AUC", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("ROC-AUC")
    for i, val in enumerate(df_sorted["roc_auc"]):
        axes[1].text(val + 0.003, i, f"{val:.4f}", va="center", fontsize=9)
    axes[1].set_xlim(0, 1.0)

    plt.tight_layout()
    plt.savefig(output_path, dpi=130)
    plt.close(fig)


def save_comparison_reports(
    comparison_df: pd.DataFrame,
    best_model_info: dict[str, Any],
    threshold_summary: dict[str, Any],
    calibration_summary: dict[str, Any],
    tuning_results: dict[str, Any],
    phase3_reports_dir: Path,
) -> None:
    """Save model_metrics.csv, model_comparison.json, best_model_report.json, and model_evaluation_report.md."""
    phase3_reports_dir.mkdir(parents=True, exist_ok=True)

    comparison_df.to_csv(phase3_reports_dir / "model_metrics.csv", index=False)

    comp_payload = {
        "primary_selection_metric": "pr_auc",
        "models": comparison_df.to_dict(orient="records"),
    }
    with open(phase3_reports_dir / "model_comparison.json", "w", encoding="utf-8") as f:
        json.dump(comp_payload, f, indent=2)

    best_payload = {
        **best_model_info,
        "threshold_summary": threshold_summary,
        "calibration_summary": {
            "model_name": calibration_summary.get("model_name"),
            "original": calibration_summary.get("original"),
            "sigmoid": calibration_summary.get("sigmoid"),
            "isotonic": calibration_summary.get("isotonic"),
            "recommended_calibration": calibration_summary.get("recommended_calibration"),
        },
        "tuning_summary": tuning_results,
    }
    with open(phase3_reports_dir / "best_model_report.json", "w", encoding="utf-8") as f:
        json.dump(best_payload, f, indent=2)

    lines = [
        "# ArthNirikshan AI — Phase 3 Model Evaluation Report",
        "",
        "## 1. Model Comparison (Validation Set, Default Threshold = 0.50)",
        "",
        "| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | Balanced Acc | Specificity | Brier | Log Loss | Train (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in comparison_df.iterrows():
        lines.append(
            f"| {r['model_name']} | {r['pr_auc']:.4f} | {r['roc_auc']:.4f} | {r['precision']:.4f} | "
            f"{r['recall']:.4f} | {r['f1_score']:.4f} | {r['balanced_accuracy']:.4f} | "
            f"{r['specificity']:.4f} | {r['brier_score']:.4f} | {r['log_loss']:.4f} | {r['train_duration_sec']:.2f} |"
        )

    lines.extend([
        "",
        "## 2. Best Model Selection",
        f"- **Selected Model:** `{best_model_info['best_model_name']}`",
        f"- **Rationale:** {best_model_info['selection_rationale']}",
        "",
        "## 3. Threshold Optimization Summary",
        f"- **Default (0.50):** Precision={threshold_summary['default_0_50']['precision']:.4f}, Recall={threshold_summary['default_0_50']['recall']:.4f}, F1={threshold_summary['default_0_50']['f1_score']:.4f}",
        f"- **Best F1 ({threshold_summary['best_f1']['threshold']:.2f}):** Precision={threshold_summary['best_f1']['precision']:.4f}, Recall={threshold_summary['best_f1']['recall']:.4f}, F1={threshold_summary['best_f1']['f1_score']:.4f}",
        f"- **Cost-Sensitive ({threshold_summary['cost_sensitive']['threshold']:.2f}):** Expected Cost={threshold_summary['cost_sensitive']['expected_cost']:.0f} (FN cost={threshold_summary['cost_assumptions']['cost_fn']}, FP cost={threshold_summary['cost_assumptions']['cost_fp']})",
        "",
        "## 4. Probability Calibration",
        f"- **Recommended Calibration:** `{calibration_summary.get('recommended_calibration')}`",
        f"- **Original:** Brier={calibration_summary['original']['brier_score']:.4f}, LogLoss={calibration_summary['original']['log_loss']:.4f}",
        f"- **Sigmoid:** Brier={calibration_summary['sigmoid']['brier_score']:.4f}, LogLoss={calibration_summary['sigmoid']['log_loss']:.4f}",
        f"- **Isotonic:** Brier={calibration_summary['isotonic']['brier_score']:.4f}, LogLoss={calibration_summary['isotonic']['log_loss']:.4f}",
    ])

    (phase3_reports_dir / "model_evaluation_report.md").write_text("\n".join(lines), encoding="utf-8")
