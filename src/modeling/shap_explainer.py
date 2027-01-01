"""SHAP explainability for the selected best credit-risk model."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

from config import RANDOM_STATE, SHAP_SAMPLE_SIZE

logger = logging.getLogger("arthnirikshan.modeling.shap")


def generate_shap_explanations(
    model: Any,
    model_name: str,
    X_val_proc: Any,
    feature_names: list[str],
    shap_figures_dir: Path,
    shap_summary_csv: Path,
    sample_size: int = SHAP_SAMPLE_SIZE,
    random_state: int = RANDOM_STATE,
) -> pd.DataFrame:
    """Compute SHAP values on a representative validation sample and save plots + summary CSV."""
    shap_figures_dir.mkdir(parents=True, exist_ok=True)
    shap_summary_csv.parent.mkdir(parents=True, exist_ok=True)

    n_rows = X_val_proc.shape[0]
    rng = np.random.default_rng(random_state)
    n_sample = min(sample_size, n_rows)
    sample_idx = rng.choice(n_rows, size=n_sample, replace=False)

    X_sample = X_val_proc[sample_idx]
    if hasattr(X_sample, "toarray"):
        X_sample_dense = X_sample.toarray()
    else:
        X_sample_dense = np.asarray(X_sample)

    X_sample_df = pd.DataFrame(X_sample_dense, columns=feature_names)

    logger.info("Computing SHAP values for %s on %d validation samples...", model_name, n_sample)
    if model_name in {"xgboost", "lightgbm", "random_forest"}:
        explainer = shap.TreeExplainer(model)
        shap_vals = explainer.shap_values(X_sample_df)
    else:
        explainer = shap.LinearExplainer(model, X_sample_df)
        shap_vals = explainer.shap_values(X_sample_df)

    # Handle binary classification list/3D array outputs (e.g. RandomForest)
    if isinstance(shap_vals, list):
        shap_arr = np.asarray(shap_vals[1], dtype=float)
    elif np.asarray(shap_vals).ndim == 3:
        shap_arr = np.asarray(shap_vals)[:, :, 1]
    else:
        shap_arr = np.asarray(shap_vals, dtype=float)

    mean_abs_shap = np.abs(shap_arr).mean(axis=0)
    mean_signed_shap = shap_arr.mean(axis=0)

    summary_df = pd.DataFrame({
        "feature_name": feature_names,
        "mean_abs_shap": mean_abs_shap,
        "mean_signed_shap": mean_signed_shap,
    }).sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)
    summary_df["rank"] = np.arange(1, len(summary_df) + 1)
    summary_df.to_csv(shap_summary_csv, index=False)

    # 1. SHAP Summary (Beeswarm)
    plt.figure(figsize=(10, 7))
    shap.summary_plot(shap_arr, X_sample_df, max_display=20, show=False)
    plt.title(f"SHAP Summary Plot ({model_name}, n={n_sample})", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(shap_figures_dir / "shap_summary.png", dpi=130, bbox_inches="tight")
    plt.close()

    # 2. SHAP Global Bar Plot
    plt.figure(figsize=(10, 7))
    shap.summary_plot(shap_arr, X_sample_df, plot_type="bar", max_display=20, show=False)
    plt.title(f"SHAP Global Feature Importance ({model_name})", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(shap_figures_dir / "shap_bar.png", dpi=130, bbox_inches="tight")
    plt.close()

    # 3. SHAP Dependence Plot for Top Feature
    top_feature = str(summary_df.iloc[0]["feature_name"])
    plt.figure(figsize=(8, 5.5))
    shap.dependence_plot(top_feature, shap_arr, X_sample_df, show=False)
    plt.title(f"SHAP Dependence: {top_feature} ({model_name})", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(shap_figures_dir / "shap_dependence.png", dpi=130, bbox_inches="tight")
    plt.close()

    logger.info("Saved SHAP plots to %s and summary to %s", shap_figures_dir, shap_summary_csv)
    return summary_df
