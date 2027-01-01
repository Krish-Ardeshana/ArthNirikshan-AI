"""Dedicated applicant-form-only model investigation for Phase 6 Model Readiness Gate.

Trains and compares Logistic Regression, Random Forest, XGBoost, and LightGBM
using ONLY the 37 features realistically available from the 7-section applicant form,
then compares against the full 220-feature Phase 3 model without replacing it blindly.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import DEFAULT_THRESHOLD, REPORTS_DIR
from modeling.data_loader import load_modeling_data
from modeling.data_splitter import create_stratified_split
from modeling.evaluate_models import compute_classification_metrics
from modeling.feature_coverage_audit import APPLICANT_FORM_AVAILABLE_FEATURES
from modeling.model_factory import CANDIDATE_MODEL_NAMES
from modeling.preprocessing_pipeline import build_preprocessing_pipeline
from modeling.train_models import fit_single_model


def run_applicant_form_experiment() -> dict[str, Any]:
    """Compare 4 candidate models trained strictly on the 37 applicant-form features."""
    out_dir = REPORTS_DIR / "phase6"
    out_dir.mkdir(parents=True, exist_ok=True)

    data = load_modeling_data()
    form_cols = [c for c in APPLICANT_FORM_AVAILABLE_FEATURES if c in data.X_train.columns]
    X_form = data.X_train[form_cols].copy()

    num_cols = X_form.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = [c for c in X_form.columns if c not in num_cols]

    split = create_stratified_split(X_form, data.y_train)

    prep_scaled = build_preprocessing_pipeline(num_cols, cat_cols, scale_numeric=True)
    prep_unscaled = build_preprocessing_pipeline(num_cols, cat_cols, scale_numeric=False)

    X_tr_s = prep_scaled.fit_transform(split.X_train)
    X_val_s = prep_scaled.transform(split.X_val)

    X_tr_u = prep_unscaled.fit_transform(split.X_train)
    X_val_u = prep_unscaled.transform(split.X_val)

    results: list[dict[str, Any]] = []
    for name in CANDIDATE_MODEL_NAMES:
        X_tr_m = X_tr_s if name == "logistic_regression" else X_tr_u
        X_val_m = X_val_s if name == "logistic_regression" else X_val_u
        res = fit_single_model(name, X_tr_m, split.y_train, X_val_m, split.y_val)
        m = compute_classification_metrics(split.y_val, res.val_probabilities, DEFAULT_THRESHOLD)
        m["model_name"] = name
        m["train_duration_sec"] = res.train_duration_sec
        results.append(m)

    results_sorted = sorted(results, key=lambda r: r["pr_auc"], reverse=True)
    best_form = results_sorted[0]

    # Load Phase 5 coverage comparison for baseline reference
    cov_path = REPORTS_DIR / "phase5" / "feature_coverage_summary.json"
    cov_ref = json.loads(cov_path.read_text(encoding="utf-8")) if cov_path.exists() else {}

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "applicant_form_feature_count": len(form_cols),
        "candidates": results_sorted,
        "best_dedicated_form_model": best_form,
        "full_220_feature_reference": cov_ref.get("full_feature_metrics", {}),
        "masked_220_feature_reference": cov_ref.get("applicant_form_metrics", {}),
        "readiness_decision": (
            "STAGING_GATED"
            if best_form["pr_auc"] < 0.32
            else "PRODUCTION_CANDIDATE"
        ),
    }

    with open(out_dir / "applicant_form_experiment.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    lines = [
        "# ArthNirikshan AI — Phase 6 Model Readiness Gate Report",
        "",
        f"- **Generated (UTC):** {summary['generated_at_utc']}",
        f"- **Applicant-Form Feature Count:** {len(form_cols)} of 220",
        f"- **Readiness Decision:** `{summary['readiness_decision']}`",
        "",
        "## 1. Dedicated 37-Feature Applicant-Form Model Comparison (20% Holdout Validation)",
        "",
        "| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | Brier | Log Loss | Train (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in results_sorted:
        lines.append(
            f"| {r['model_name']} | {r['pr_auc']:.4f} | {r['roc_auc']:.4f} | {r['precision']:.4f} | "
            f"{r['recall']:.4f} | {r['f1_score']:.4f} | {r['brier_score']:.4f} | {r['log_loss']:.4f} | {r['train_duration_sec']:.2f} |"
        )

    full_ref = cov_ref.get("full_feature_metrics", {})
    masked_ref = cov_ref.get("applicant_form_metrics", {})
    lines.extend([
        "",
        "## 2. Comparison Against 220-Feature Deployed Model",
        f"- **Full 220-Feature Model:** PR-AUC=`{full_ref.get('pr_auc', 0):.4f}`, ROC-AUC=`{full_ref.get('roc_auc', 0):.4f}`",
        f"- **220-Feature Model (with 183 median-imputed):** PR-AUC=`{masked_ref.get('pr_auc', 0):.4f}`, ROC-AUC=`{masked_ref.get('roc_auc', 0):.4f}`",
        f"- **Best Dedicated 37-Feature Model (`{best_form['model_name']}`):** PR-AUC=`{best_form['pr_auc']:.4f}`, ROC-AUC=`{best_form['roc_auc']:.4f}`",
        "",
        "## 3. Deployment Gate Policy",
        "- Because the 37-feature applicant form lacks credit bureau, installment payment, and prior loan histories, predictive discrimination (PR-AUC) remains materially lower than the 220-feature model.",
        "- **Action:** Deploy the public platform in **staging/decision-support mode** with explicit `Limited Feature Coverage` warnings and non-decision disclaimers. Do not represent applicant-form-only scores as standalone lending approvals or rejections.",
    ])

    (out_dir / "model_readiness_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Best dedicated 37-feature model: {best_form['model_name']} PR-AUC={best_form['pr_auc']:.4f}, ROC-AUC={best_form['roc_auc']:.4f}")
    return summary


if __name__ == "__main__":
    run_applicant_form_experiment()
