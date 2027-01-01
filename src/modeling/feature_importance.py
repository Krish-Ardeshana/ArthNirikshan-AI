"""Feature importance extraction and visualization for ArthNirikshan AI Phase 3."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

logger = logging.getLogger("arthnirikshan.modeling.feature_importance")


def extract_model_feature_importance(
    model: Any,
    feature_names: list[str],
    model_name: str,
) -> pd.DataFrame:
    """Extract native feature importance (coefficients or tree importances) as a ranked DataFrame."""
    if hasattr(model, "feature_importances_"):
        importances = np.asarray(model.feature_importances_, dtype=float)
        imp_type = "tree_importance"
    elif hasattr(model, "coef_"):
        importances = np.abs(np.asarray(model.coef_, dtype=float).ravel())
        imp_type = "abs_coefficient"
    else:
        raise ValueError(f"Model {model_name} does not expose feature_importances_ or coef_.")

    if len(importances) != len(feature_names):
        feature_names = [f"f_{i}" for i in range(len(importances))]

    df = pd.DataFrame({
        "feature_name": feature_names,
        "importance": importances,
        "importance_type": imp_type,
        "model_name": model_name,
    })
    df = df.sort_values("importance", ascending=False).reset_index(drop=True)
    df["rank"] = np.arange(1, len(df) + 1)
    return df


def plot_top_feature_importance(
    importance_df: pd.DataFrame,
    output_path: Path,
    top_n: int = 20,
    model_name: str = "Best Model",
) -> None:
    """Plot Top N features horizontal bar chart."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    top_df = importance_df.head(top_n).sort_values("importance", ascending=True)

    fig, ax = plt.subplots(figsize=(9, 7))
    ax.barh(top_df["feature_name"], top_df["importance"], color="#2b6cb0")
    ax.set_title(f"Top {top_n} Predictive Features ({model_name})", fontsize=12, fontweight="bold")
    ax.set_xlabel("Importance Score (Non-Causal)")
    plt.tight_layout()
    plt.savefig(output_path, dpi=130)
    plt.close(fig)
