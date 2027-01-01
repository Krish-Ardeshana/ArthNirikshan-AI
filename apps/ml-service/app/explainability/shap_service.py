"""SHAP individual prediction explainability for FastAPI ML Service."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import shap

from app.schemas.prediction import FeatureContribution

logger = logging.getLogger("arthnirikshan.ml.shap")


class ShapExplainerService:
    """Computes individual SHAP explanations and maps internal names to feature descriptions."""

    def __init__(self, pipeline: Any, feature_dict_path: Path) -> None:
        self.pipeline = pipeline
        self.descriptions = self._load_descriptions(feature_dict_path)
        self.preprocessor = pipeline.named_steps["preprocessor"]
        self.classifier = pipeline.named_steps["classifier"]
        self.transformed_names = self._get_transformed_names()
        self.explainer = self._init_explainer()

    def _load_descriptions(self, path: Path) -> dict[str, str]:
        if not path.exists():
            logger.warning("Feature dictionary not found at %s; using fallback names.", path)
            return {}
        df = pd.read_csv(path)
        return dict(zip(df["feature_name"].astype(str), df["description"].astype(str)))

    def _get_transformed_names(self) -> list[str]:
        ct = self.preprocessor.named_steps["features"]
        try:
            return [str(n).replace("num__", "").replace("cat__", "") for n in ct.get_feature_names_out()]
        except Exception:
            return []

    def _init_explainer(self) -> Any:
        try:
            return shap.TreeExplainer(self.classifier)
        except Exception as exc:
            logger.warning("Could not initialize SHAP TreeExplainer: %s", exc)
            return None

    def _describe_feature(self, transformed_name: str) -> str:
        if transformed_name in self.descriptions:
            return self.descriptions[transformed_name]
        # Handle one-hot encoded categorical names like NAME_EDUCATION_TYPE_Higher education
        for base_col, desc in self.descriptions.items():
            if transformed_name.startswith(f"{base_col}_"):
                category_val = transformed_name[len(base_col) + 1 :]
                return f"{desc} ({category_val})"
        return transformed_name.replace("_", " ").title()

    def explain_single(self, raw_row_df: pd.DataFrame, top_k: int = 8) -> tuple[str, list[FeatureContribution]]:
        """Return (status, top_k FeatureContribution items) without fabricating on error."""
        if self.explainer is None:
            return "unavailable", []

        try:
            X_trans = self.preprocessor.transform(raw_row_df)
            if hasattr(X_trans, "toarray"):
                X_dense = X_trans.toarray()
            else:
                X_dense = np.asarray(X_trans)

            shap_vals = self.explainer.shap_values(X_dense)
            if isinstance(shap_vals, list):
                vec = np.asarray(shap_vals[1], dtype=float).ravel()
            elif np.asarray(shap_vals).ndim == 3:
                vec = np.asarray(shap_vals)[0, :, 1]
            else:
                vec = np.asarray(shap_vals, dtype=float).ravel()

            names = self.transformed_names or [f"feature_{i}" for i in range(len(vec))]
            top_indices = np.argsort(np.abs(vec))[::-1][:top_k]

            contributions: list[FeatureContribution] = []
            for idx in top_indices:
                val = float(vec[idx])
                fname = names[idx]
                contributions.append(
                    FeatureContribution(
                        feature_name=fname,
                        description=self._describe_feature(fname),
                        contribution=round(val, 6),
                        direction="increases_risk" if val >= 0 else "decreases_risk",
                    )
                )
            return "available", contributions
        except Exception as exc:
            logger.error("SHAP explanation failed: %s", exc)
            return "unavailable", []
