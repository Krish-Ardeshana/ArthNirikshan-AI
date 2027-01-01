"""Leakage-safe scikit-learn preprocessing pipeline for ArthNirikshan AI Phase 3."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

logger = logging.getLogger("arthnirikshan.modeling.preprocessing")


class DataFrameSanitizer(BaseEstimator, TransformerMixin):
    """Sanitize numeric infinities and pandas StringDtype/NA values for sklearn compatibility."""

    def __init__(self, numeric_cols: list[str], categorical_cols: list[str]) -> None:
        self.numeric_cols = numeric_cols
        self.categorical_cols = categorical_cols

    def fit(self, X: pd.DataFrame, y: Any = None) -> "DataFrameSanitizer":
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        out = X.copy()
        for col in self.numeric_cols:
            if col in out.columns:
                arr = out[col].to_numpy(dtype=np.float64, copy=False)
                if np.isinf(arr).any():
                    out[col] = np.where(np.isinf(arr), np.nan, arr)
        for col in self.categorical_cols:
            if col in out.columns:
                # Convert pandas StringDtype / pd.NA to object with np.nan
                s = out[col].astype("object")
                out[col] = s.where(pd.notna(s), np.nan)
        return out


def build_preprocessing_pipeline(
    numeric_cols: list[str],
    categorical_cols: list[str],
    scale_numeric: bool = False,
) -> Pipeline:
    """Build a leakage-safe ColumnTransformer wrapped in a Pipeline.

    - Numeric: median imputation (+ StandardScaler if scale_numeric=True, e.g. Logistic Regression)
    - Categorical: constant 'MISSING' imputation + OneHotEncoder(handle_unknown='ignore', sparse_output=True)
    """
    num_steps: list[tuple[str, Any]] = [
        ("imputer", SimpleImputer(strategy="median")),
    ]
    if scale_numeric:
        num_steps.append(("scaler", StandardScaler()))
    num_pipeline = Pipeline(steps=num_steps)

    cat_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="constant", fill_value="MISSING")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=True, dtype=np.float32)),
        ]
    )

    transformers = []
    if numeric_cols:
        transformers.append(("num", num_pipeline, numeric_cols))
    if categorical_cols:
        transformers.append(("cat", cat_pipeline, categorical_cols))

    column_transformer = ColumnTransformer(
        transformers=transformers,
        remainder="drop",
        sparse_threshold=0.3,
    )

    return Pipeline(
        steps=[
            ("sanitizer", DataFrameSanitizer(numeric_cols=numeric_cols, categorical_cols=categorical_cols)),
            ("features", column_transformer),
        ]
    )


def get_feature_names_from_pipeline(fitted_pipeline: Pipeline) -> list[str]:
    """Extract clean output feature names from a fitted preprocessing pipeline."""
    ct: ColumnTransformer = fitted_pipeline.named_steps["features"]
    try:
        names = ct.get_feature_names_out()
        return [str(n).replace("num__", "").replace("cat__", "") for n in names]
    except Exception:
        return []
