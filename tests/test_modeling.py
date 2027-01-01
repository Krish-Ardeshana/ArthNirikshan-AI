"""Automated unit tests for ArthNirikshan AI Phase 3 modeling modules."""

from __future__ import annotations

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "ml-project" / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import ID_COL, TARGET_COL
from modeling.calibration import evaluate_probability_calibration
from modeling.data_loader import load_modeling_data
from modeling.data_splitter import create_stratified_split
from modeling.evaluate_models import compute_classification_metrics
from modeling.feature_importance import extract_model_feature_importance
from modeling.model_comparison import build_comparison_table, select_best_model
from modeling.model_factory import CANDIDATE_MODEL_NAMES, compute_scale_pos_weight
from modeling.model_registry import save_best_model_bundle
from modeling.preprocessing_pipeline import build_preprocessing_pipeline, get_feature_names_from_pipeline
from modeling.threshold_optimizer import analyze_thresholds
from modeling.train_models import fit_single_model


def _make_synthetic_dataset(n: int = 120, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    y = np.array([0] * int(n * 0.85) + [1] * (n - int(n * 0.85)))
    rng.shuffle(y)

    train_df = pd.DataFrame({
        ID_COL: np.arange(1000, 1000 + n),
        TARGET_COL: y,
        "NUM_1": rng.normal(loc=y * 1.5, scale=1.0),
        "NUM_2": np.where(rng.random(n) < 0.1, np.nan, rng.uniform(0, 100, n)),
        "CAT_1": rng.choice(["A", "B", None], size=n, p=[0.5, 0.4, 0.1]),
    })
    test_df = pd.DataFrame({
        ID_COL: np.arange(5000, 5020),
        "NUM_1": rng.normal(loc=0.2, scale=1.0, size=20),
        "NUM_2": rng.uniform(0, 100, 20),
        "CAT_1": rng.choice(["A", "B", "UNKNOWN_CAT"], size=20),
    })
    return train_df, test_df


def test_data_loader_and_leakage_prevention(tmp_path: Path):
    train_df, test_df = _make_synthetic_dataset()
    tr_p = tmp_path / "train.parquet"
    te_p = tmp_path / "test.parquet"
    train_df.to_parquet(tr_p, index=False)
    test_df.to_parquet(te_p, index=False)

    loaded = load_modeling_data(tr_p, te_p)
    assert TARGET_COL not in loaded.X_train.columns
    assert ID_COL not in loaded.X_train.columns
    assert ID_COL not in loaded.X_test.columns
    assert list(loaded.X_train.columns) == list(loaded.X_test.columns)
    assert len(loaded.y_train) == len(train_df)


def test_stratified_split_and_preprocessing_unknown_categories():
    train_df, test_df = _make_synthetic_dataset(100)
    X = train_df.drop(columns=[TARGET_COL, ID_COL])
    y = train_df[TARGET_COL]

    split = create_stratified_split(X, y, val_size=0.2, random_state=42)
    assert abs(split.metadata["train_positive_rate"] - split.metadata["val_positive_rate"]) < 0.05

    prep = build_preprocessing_pipeline(["NUM_1", "NUM_2"], ["CAT_1"], scale_numeric=True)
    X_tr_p = prep.fit_transform(split.X_train)
    X_val_p = prep.transform(split.X_val)
    X_te_p = prep.transform(test_df.drop(columns=[ID_COL]))

    assert X_tr_p.shape[1] == X_val_p.shape[1] == X_te_p.shape[1]
    assert not np.isnan(X_te_p.toarray() if hasattr(X_te_p, "toarray") else X_te_p).any()


def test_imbalance_training_metrics_thresholds_calibration_and_registry(tmp_path: Path):
    train_df, test_df = _make_synthetic_dataset(150)
    X = train_df.drop(columns=[TARGET_COL, ID_COL])
    y = train_df[TARGET_COL]

    assert compute_scale_pos_weight(y) > 1.0

    split = create_stratified_split(X, y, val_size=0.2, random_state=42)
    prep = build_preprocessing_pipeline(["NUM_1", "NUM_2"], ["CAT_1"], scale_numeric=False)
    X_tr_p = prep.fit_transform(split.X_train)
    X_val_p = prep.transform(split.X_val)
    feat_names = get_feature_names_from_pipeline(prep)

    metrics_rows = []
    results_map = {}
    for name in CANDIDATE_MODEL_NAMES:
        custom = {"n_estimators": 10} if name in {"random_forest", "xgboost", "lightgbm"} else {"max_iter": 200}
        res = fit_single_model(name, X_tr_p, split.y_train, X_val_p, split.y_val, custom_params=custom, use_early_stopping=False)
        results_map[name] = res
        assert np.all((res.val_probabilities >= 0.0) & (res.val_probabilities <= 1.0))
        m = compute_classification_metrics(split.y_val, res.val_probabilities, threshold=0.50)
        m["model_name"] = name
        m["train_duration_sec"] = res.train_duration_sec
        m["predict_duration_sec"] = res.predict_duration_sec
        metrics_rows.append(m)

    comp_df = build_comparison_table(metrics_rows)
    best_info = select_best_model(comp_df)
    best_name = best_info["best_model_name"]
    best_res = results_map[best_name]

    thr_df, thr_summary = analyze_thresholds(split.y_val, best_res.val_probabilities)
    assert not thr_df.empty
    assert "cost_sensitive" in thr_summary

    cal_res = evaluate_probability_calibration(
        best_res.model,
        X_tr_p,
        split.y_train,
        X_val_p,
        split.y_val,
        best_res.val_probabilities,
        tmp_path / "cal.png",
        best_name,
    )
    assert cal_res["recommended_calibration"] in {"original", "sigmoid", "isotonic"}

    fi_df = extract_model_feature_importance(best_res.model, feat_names, best_name)
    assert len(fi_df) == len(feat_names)

    paths = save_best_model_bundle(
        preprocessor=prep,
        model=best_res.model,
        model_name=best_name,
        feature_names=list(X.columns),
        threshold_config=thr_summary,
        model_metadata={"val": best_info["winner_metrics"]},
        training_config={"seed": 42},
        best_dir=tmp_path / "best",
        preprocessors_dir=tmp_path / "prep",
        metadata_dir=tmp_path / "meta",
    )
    loaded_pipe = joblib.load(paths["best_model"])
    test_probs = loaded_pipe.predict_proba(test_df.drop(columns=[ID_COL]))[:, 1]
    assert len(test_probs) == len(test_df)
    assert np.all((test_probs >= 0.0) & (test_probs <= 1.0))
