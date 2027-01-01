"""Feature coverage & applicant-form prediction reliability validation for Phase 5."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import FIGURES_DIR, MODELS_BEST_DIR, REPORTS_DIR
from modeling.data_loader import load_modeling_data
from modeling.data_splitter import create_stratified_split

APPLICANT_FORM_AVAILABLE_FEATURES = [
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "FLAG_OWN_CAR",
    "FLAG_OWN_REALTY",
    "CNT_CHILDREN",
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "AMT_GOODS_PRICE",
    "NAME_INCOME_TYPE",
    "NAME_EDUCATION_TYPE",
    "NAME_FAMILY_STATUS",
    "NAME_HOUSING_TYPE",
    "DAYS_BIRTH",
    "DAYS_EMPLOYED",
    "OWN_CAR_AGE",
    "OCCUPATION_TYPE",
    "CNT_FAM_MEMBERS",
    "EXT_SOURCE_1",
    "EXT_SOURCE_2",
    "EXT_SOURCE_3",
    "EMPLOYMENT_DAYS_ANOMALY",
    "EMPLOYMENT_YEARS",
    "AGE_YEARS",
    "EMPLOYMENT_TO_AGE_RATIO",
    "CREDIT_TO_INCOME",
    "ANNUITY_TO_INCOME",
    "GOODS_PRICE_TO_CREDIT",
    "CREDIT_TO_EMPLOYMENT",
    "INCOME_PER_PERSON",
    "CREDIT_PER_PERSON",
    "ANNUITY_PER_PERSON",
    "EXT_SOURCE_MEAN",
    "EXT_SOURCE_MIN",
    "EXT_SOURCE_MAX",
    "EXT_SOURCE_STD",
    "EXT_SOURCE_MISSING_COUNT",
]


def run_feature_coverage_audit() -> dict[str, Any]:
    """Compare full-feature validation performance vs applicant-form-only feature availability."""
    out_dir = REPORTS_DIR / "phase5"
    fig_dir = FIGURES_DIR / "phase5"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    data = load_modeling_data()
    split = create_stratified_split(data.X_train, data.y_train)
    pipeline = joblib.load(MODELS_BEST_DIR / "best_model.joblib")

    y_true = split.y_val.to_numpy(dtype=int)

    # 1. Full 220-feature validation
    probs_full = np.clip(pipeline.predict_proba(split.X_val)[:, 1], 1e-15, 1.0 - 1e-15)

    # 2. Applicant-form-only simulation (mask unavailable historical/auxiliary columns to NaN)
    X_val_form = split.X_val.copy()
    keep_set = set(APPLICANT_FORM_AVAILABLE_FEATURES)
    masked_cols = [c for c in X_val_form.columns if c not in keep_set]
    for c in masked_cols:
        X_val_form[c] = np.nan
    probs_form = np.clip(pipeline.predict_proba(X_val_form)[:, 1], 1e-15, 1.0 - 1e-15)

    def _metrics(p: np.ndarray) -> dict[str, float]:
        return {
            "pr_auc": round(float(average_precision_score(y_true, p)), 6),
            "roc_auc": round(float(roc_auc_score(y_true, p)), 6),
            "brier_score": round(float(brier_score_loss(y_true, p)), 6),
            "log_loss": round(float(log_loss(y_true, p)), 6),
            "mean_predicted_prob": round(float(p.mean()), 6),
        }

    m_full = _metrics(probs_full)
    m_form = _metrics(probs_form)

    pr_drop = round(m_full["pr_auc"] - m_form["pr_auc"], 6)
    roc_drop = round(m_full["roc_auc"] - m_form["roc_auc"], 6)
    mean_abs_shift = round(float(np.abs(probs_full - probs_form).mean()), 6)

    # Plot comparison
    fig, ax = plt.subplots(figsize=(8, 4.8))
    labels = ["PR-AUC", "ROC-AUC", "Brier Score"]
    full_vals = [m_full["pr_auc"], m_full["roc_auc"], m_full["brier_score"]]
    form_vals = [m_form["pr_auc"], m_form["roc_auc"], m_form["brier_score"]]
    x = np.arange(len(labels))
    w = 0.35
    ax.bar(x - w / 2, full_vals, width=w, label="Full 220 Features", color="#14532d")
    ax.bar(x + w / 2, form_vals, width=w, label=f"Applicant Form Only ({len(keep_set)} Features)", color="#b45309")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 1.0)
    ax.set_title("Validation Performance: Full Features vs Applicant-Form Availability", fontsize=11, fontweight="bold")
    ax.legend()
    plt.tight_layout()
    plt.savefig(fig_dir / "feature_coverage_comparison.png", dpi=130)
    plt.close(fig)

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_model_features": int(split.X_val.shape[1]),
        "applicant_form_features_count": len(keep_set),
        "masked_historical_features_count": len(masked_cols),
        "coverage_ratio": round(len(keep_set) / split.X_val.shape[1], 4),
        "full_feature_metrics": m_full,
        "applicant_form_metrics": m_form,
        "pr_auc_drop": pr_drop,
        "roc_auc_drop": roc_drop,
        "mean_abs_probability_shift": mean_abs_shift,
        "recommendation": (
            "Applicant-form-only predictions incur measurable discrimination loss because 183 historical bureau/payment "
            "features are median-imputed. Predictions under Limited Feature Coverage must display a reliability warning, "
            "and a dedicated applicant-form-only model should be trained in a future phase if bureau integrations are unavailable."
        ),
    }

    with open(out_dir / "feature_coverage_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    lines = [
        "# ArthNirikshan AI — Phase 5 Feature Coverage & Prediction Reliability Report",
        "",
        f"- **Full Model Features:** {summary['total_model_features']}",
        f"- **Applicant-Form Available Features:** {summary['applicant_form_features_count']} ({summary['coverage_ratio'] * 100:.1f}%)",
        f"- **Median-Imputed Historical Features:** {summary['masked_historical_features_count']}",
        "",
        "## Validation Comparison (n = 61,503 holdout applicants)",
        "",
        "| Mode | PR-AUC | ROC-AUC | Brier Score | Log Loss | Mean Pred Prob |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Full 220 Features | {m_full['pr_auc']:.4f} | {m_full['roc_auc']:.4f} | {m_full['brier_score']:.4f} | {m_full['log_loss']:.4f} | {m_full['mean_predicted_prob']:.4f} |",
        f"| Applicant Form Only | {m_form['pr_auc']:.4f} | {m_form['roc_auc']:.4f} | {m_form['brier_score']:.4f} | {m_form['log_loss']:.4f} | {m_form['mean_predicted_prob']:.4f} |",
        "",
        "## Key Findings",
        f"- **PR-AUC Drop:** `{pr_drop:.4f}`",
        f"- **ROC-AUC Drop:** `{roc_drop:.4f}`",
        f"- **Mean Absolute Probability Shift:** `{mean_abs_shift:.4f}`",
        "",
        "## Operational Recommendation",
        f"- {summary['recommendation']}",
    ]
    (out_dir / "feature_coverage_report.md").write_text("\n".join(lines), encoding="utf-8")
    return summary


if __name__ == "__main__":
    run_feature_coverage_audit()
