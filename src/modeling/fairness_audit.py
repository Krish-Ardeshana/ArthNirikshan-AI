"""Responsible AI & Fairness Auditing module for ArthNirikshan AI Phase 5."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    precision_score,
    recall_score,
    roc_auc_score,
)

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import DEFAULT_THRESHOLD, FIGURES_DIR, MODELS_BEST_DIR, REPORTS_DIR
from modeling.data_loader import load_modeling_data
from modeling.data_splitter import create_stratified_split

logger = logging.getLogger("arthnirikshan.modeling.fairness")


def _wilson_ci(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Compute 95% Wilson score confidence interval for a binomial proportion."""
    if total == 0:
        return 0.0, 0.0
    p = successes / total
    denom = 1.0 + (z ** 2) / total
    center = (p + (z ** 2) / (2 * total)) / denom
    half = (z * np.sqrt((p * (1.0 - p) + (z ** 2) / (4 * total)) / total)) / denom
    return round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)


def compute_group_fairness_metrics(
    df: pd.DataFrame,
    group_col: str,
    y_col: str = "y_true",
    prob_col: str = "y_prob",
    threshold: float = DEFAULT_THRESHOLD,
    min_group_size: int = 50,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Compute per-group performance and fairness indicators for a demographic/socioeconomic attribute."""
    rows: list[dict[str, Any]] = []
    skipped_small: list[str] = []

    for group_val, grp in df.groupby(group_col, dropna=False, observed=True):
        label = "Missing" if pd.isna(group_val) else str(group_val)
        n = len(grp)
        if n < min_group_size:
            skipped_small.append(f"{label} (n={n})")
            continue

        y_true = grp[y_col].to_numpy(dtype=int)
        y_prob = grp[prob_col].to_numpy(dtype=float)
        y_pred = (y_prob >= threshold).astype(int)

        pos_count = int(y_true.sum())
        prevalence = float(pos_count / n)
        ci_low, ci_high = _wilson_ci(pos_count, n)
        selection_rate = float(y_pred.mean())
        avg_prob = float(y_prob.mean())

        tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
        fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0
        prec = float(precision_score(y_true, y_pred, zero_division=0))
        rec = float(recall_score(y_true, y_pred, zero_division=0))

        has_both_classes = len(np.unique(y_true)) == 2
        roc = float(roc_auc_score(y_true, y_prob)) if has_both_classes else np.nan
        pr = float(average_precision_score(y_true, y_prob)) if has_both_classes else np.nan
        brier = float(brier_score_loss(y_true, y_prob))

        rows.append({
            "attribute": group_col,
            "group": label,
            "sample_count": int(n),
            "positive_count": pos_count,
            "positive_prevalence": round(prevalence, 4),
            "prevalence_ci_95": f"[{ci_low:.4f}, {ci_high:.4f}]",
            "avg_predicted_probability": round(avg_prob, 4),
            "selection_rate": round(selection_rate, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "fpr": round(fpr, 4),
            "fnr": round(fnr, 4),
            "roc_auc": round(roc, 4) if not np.isnan(roc) else None,
            "pr_auc": round(pr, 4) if not np.isnan(pr) else None,
            "brier_score": round(brier, 4),
        })

    metrics_df = pd.DataFrame(rows)
    if metrics_df.empty:
        return metrics_df, {"attribute": group_col, "skipped_small_groups": skipped_small}

    dp_diff = float(metrics_df["selection_rate"].max() - metrics_df["selection_rate"].min())
    eo_diff = float(metrics_df["recall"].max() - metrics_df["recall"].min())
    fpr_diff = float(metrics_df["fpr"].max() - metrics_df["fpr"].min())
    eq_odds_diff = max(eo_diff, fpr_diff)
    cal_gap = float((metrics_df["avg_predicted_probability"] - metrics_df["positive_prevalence"]).abs().max())

    summary = {
        "attribute": group_col,
        "groups_evaluated": int(len(metrics_df)),
        "skipped_small_groups": skipped_small,
        "demographic_parity_diff": round(dp_diff, 4),
        "equal_opportunity_diff": round(eo_diff, 4),
        "equalized_odds_diff": round(eq_odds_diff, 4),
        "max_calibration_gap": round(cal_gap, 4),
    }
    return metrics_df, summary


def run_fairness_audit() -> dict[str, Any]:
    """Run fairness audit on the 20% holdout validation set using the deployed Phase 3 model."""
    out_dir = REPORTS_DIR / "phase5"
    fig_dir = FIGURES_DIR / "phase5"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    data = load_modeling_data()
    split = create_stratified_split(data.X_train, data.y_train)
    pipeline = joblib.load(MODELS_BEST_DIR / "best_model.joblib")

    y_prob = np.clip(pipeline.predict_proba(split.X_val)[:, 1], 0.0, 1.0)
    eval_df = split.X_val[["AGE_YEARS", "CODE_GENDER", "AMT_INCOME_TOTAL", "NAME_INCOME_TYPE", "NAME_FAMILY_STATUS"]].copy()
    eval_df["y_true"] = split.y_val.to_numpy(dtype=int)
    eval_df["y_prob"] = y_prob

    eval_df["AGE_GROUP"] = pd.cut(
        eval_df["AGE_YEARS"],
        bins=[18, 30, 45, 60, 120],
        labels=["18-29", "30-44", "45-59", "60+"],
        right=False,
    ).astype(str)

    eval_df["INCOME_BRACKET"] = pd.qcut(
        eval_df["AMT_INCOME_TOTAL"],
        q=4,
        labels=["Q1_Low", "Q2_LowerMid", "Q3_UpperMid", "Q4_High"],
    ).astype(str)

    audit_attrs = ["AGE_GROUP", "CODE_GENDER", "INCOME_BRACKET", "NAME_INCOME_TYPE", "NAME_FAMILY_STATUS"]
    all_tables: list[pd.DataFrame] = []
    attr_summaries: list[dict[str, Any]] = []

    for attr in audit_attrs:
        tbl, summary = compute_group_fairness_metrics(eval_df, attr)
        if not tbl.empty:
            all_tables.append(tbl)
        attr_summaries.append(summary)

    combined_df = pd.concat(all_tables, ignore_index=True)
    combined_df.to_csv(out_dir / "fairness_metrics.csv", index=False)

    # Plot group recall & PR-AUC for Age Group and Gender
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, attr, title in [
        (axes[0], "AGE_GROUP", "Recall & PR-AUC by Age Group"),
        (axes[1], "CODE_GENDER", "Recall & PR-AUC by Gender"),
    ]:
        sub = combined_df[combined_df["attribute"] == attr]
        x = np.arange(len(sub))
        w = 0.35
        ax.bar(x - w / 2, sub["recall"], width=w, label="Recall (TPR)", color="#2b6cb0")
        ax.bar(x + w / 2, sub["pr_auc"].fillna(0), width=w, label="PR-AUC", color="#2f855a")
        ax.set_xticks(x)
        ax.set_xticklabels(sub["group"])
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylim(0, 1.0)
        ax.legend()
    plt.tight_layout()
    plt.savefig(fig_dir / "fairness_group_metrics.png", dpi=130)
    plt.close(fig)

    summary_payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "validation_samples": int(len(eval_df)),
        "decision_threshold": DEFAULT_THRESHOLD,
        "attribute_summaries": attr_summaries,
        "group_metrics": combined_df.to_dict(orient="records"),
        "limitations": [
            "Dataset labels reflect historical Home Credit payment difficulties, not unbiased real-world creditworthiness.",
            "Groups with fewer than 50 validation samples (e.g., CODE_GENDER=XNA) are excluded from metric estimates.",
            "Similarities in a subset of fairness metrics do not certify the model as unbiased.",
            "Uncalibrated scale_pos_weight=11.39 probabilities shift selection rates upward at threshold 0.50.",
        ],
    }

    with open(out_dir / "fairness_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary_payload, f, indent=2)

    md_lines = [
        "# ArthNirikshan AI — Phase 5 Responsible AI & Fairness Audit Report",
        "",
        f"- **Validation Samples Evaluated:** {len(eval_df):,} (20% stratified holdout)",
        f"- **Decision Threshold:** {DEFAULT_THRESHOLD:.2f}",
        "",
        "## 1. Attribute-Level Fairness Indicators",
        "",
        "| Attribute | Groups | Demographic Parity Diff | Equal Opportunity Diff | Equalized Odds Diff | Max Calibration Gap |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for s in attr_summaries:
        if "groups_evaluated" in s:
            md_lines.append(
                f"| {s['attribute']} | {s['groups_evaluated']} | {s['demographic_parity_diff']:.4f} | "
                f"{s['equal_opportunity_diff']:.4f} | {s['equalized_odds_diff']:.4f} | {s['max_calibration_gap']:.4f} |"
            )

    md_lines.extend([
        "",
        "## 2. Statistical Limitations & Governance Notes",
        "- Historical dataset labels reflect past lending outcomes and may embed historical selection bias.",
        "- Protected attributes must never be used to automatically approve or reject real-world loans.",
        "- Observed disparities require domain investigation rather than blind feature deletion.",
    ])
    (out_dir / "fairness_audit_report.md").write_text("\n".join(md_lines), encoding="utf-8")
    logger.info("Fairness audit complete. Reports saved to %s", out_dir)
    return summary_payload


if __name__ == "__main__":
    run_fairness_audit()
