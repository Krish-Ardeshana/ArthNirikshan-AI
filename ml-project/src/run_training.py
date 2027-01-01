"""Main Phase 3 ML training, tuning, evaluation, and prediction runner for ArthNirikshan AI."""

from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import (
    COST_FALSE_NEGATIVE,
    COST_FALSE_POSITIVE,
    DEFAULT_THRESHOLD,
    MODELS_BEST_DIR,
    MODELS_CANDIDATES_DIR,
    MODELS_METADATA_DIR,
    MODELS_PREPROCESSORS_DIR,
    OPTUNA_TRIALS,
    PHASE3_FIGURES_DIR,
    PHASE3_REPORTS_DIR,
    PHASE3_SHAP_FIGURES_DIR,
    RANDOM_STATE,
    REPORTS_DIR,
    SHAP_SAMPLE_SIZE,
)
from modeling.calibration import evaluate_probability_calibration
from modeling.data_loader import load_modeling_data
from modeling.data_splitter import create_stratified_split
from modeling.evaluate_models import compute_classification_metrics, plot_evaluation_curves
from modeling.feature_importance import extract_model_feature_importance, plot_top_feature_importance
from modeling.hyperparameter_tuning import tune_all_models
from modeling.model_comparison import (
    build_comparison_table,
    plot_model_comparison,
    save_comparison_reports,
    select_best_model,
)
from modeling.model_factory import CANDIDATE_MODEL_NAMES, compute_scale_pos_weight
from modeling.model_registry import save_best_model_bundle, save_candidate_model
from modeling.preprocessing_pipeline import build_preprocessing_pipeline, get_feature_names_from_pipeline
from modeling.shap_explainer import generate_shap_explanations
from modeling.threshold_optimizer import analyze_thresholds, plot_threshold_analysis
from modeling.train_models import fit_single_model
from utils.logging_config import setup_logging


def run_phase3(
    mode: str = "all",
    force: bool = False,
    quick_trials: int | None = None,
) -> dict[str, Any]:
    """Execute Phase 3 modeling pipeline according to the requested CLI mode."""
    pipeline_start = time.perf_counter()
    PHASE3_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    PHASE3_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    PHASE3_SHAP_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_METADATA_DIR.mkdir(parents=True, exist_ok=True)

    logger = setup_logging(log_file=REPORTS_DIR / "phase3_training.log")
    logger.info("=" * 72)
    logger.info("ArthNirikshan AI — Phase 3: ML Model Development & Evaluation")
    logger.info("Mode: %s | Random State: %d", mode, RANDOM_STATE)
    logger.info("=" * 72)

    data = load_modeling_data()
    split = create_stratified_split(data.X_train, data.y_train)

    # Fit leakage-safe preprocessors strictly on training split
    prep_scaled = build_preprocessing_pipeline(data.numeric_cols, data.categorical_cols, scale_numeric=True)
    prep_unscaled = build_preprocessing_pipeline(data.numeric_cols, data.categorical_cols, scale_numeric=False)

    logger.info("Fitting preprocessors strictly on 80%% training split...")
    X_tr_scaled = prep_scaled.fit_transform(split.X_train)
    X_val_scaled = prep_scaled.transform(split.X_val)

    X_tr_unscaled = prep_unscaled.fit_transform(split.X_train)
    X_val_unscaled = prep_unscaled.transform(split.X_val)

    feature_names_scaled = get_feature_names_from_pipeline(prep_scaled)
    feature_names_unscaled = get_feature_names_from_pipeline(prep_unscaled)

    # 1. BASELINE STAGE
    baseline_path = PHASE3_REPORTS_DIR / "baseline_metrics.json"
    baseline_metrics: list[dict[str, Any]] = []
    if mode in {"baseline", "all"}:
        logger.info("--- Stage 1: Baseline Model Evaluation (threshold=0.50) ---")
        # Also evaluate unweighted Logistic Regression for imbalance comparison
        lr_unweighted = fit_single_model(
            "logistic_regression",
            X_tr_scaled,
            split.y_train,
            X_val_scaled,
            split.y_val,
            custom_params={"class_weight": None},
            use_early_stopping=False,
        )
        lr_unw_metrics = compute_classification_metrics(split.y_val, lr_unweighted.val_probabilities, DEFAULT_THRESHOLD)
        logger.info(
            "Logistic Regression (unweighted) -> PR-AUC=%.4f, ROC-AUC=%.4f",
            lr_unw_metrics["pr_auc"],
            lr_unw_metrics["roc_auc"],
        )

        for model_name in CANDIDATE_MODEL_NAMES:
            X_tr_m = X_tr_scaled if model_name == "logistic_regression" else X_tr_unscaled
            X_val_m = X_val_scaled if model_name == "logistic_regression" else X_val_unscaled
            res = fit_single_model(model_name, X_tr_m, split.y_train, X_val_m, split.y_val)
            m = compute_classification_metrics(split.y_val, res.val_probabilities, DEFAULT_THRESHOLD)
            m["model_name"] = model_name
            m["imbalance_strategy"] = res.imbalance_strategy
            m["train_duration_sec"] = res.train_duration_sec
            m["predict_duration_sec"] = res.predict_duration_sec
            baseline_metrics.append(m)
            logger.info(
                "Baseline %-20s | PR-AUC=%.4f | ROC-AUC=%.4f | F1=%.4f",
                model_name,
                m["pr_auc"],
                m["roc_auc"],
                m["f1_score"],
            )

        with open(baseline_path, "w", encoding="utf-8") as f:
            json.dump({"unweighted_logistic_regression": lr_unw_metrics, "baselines": baseline_metrics}, f, indent=2)

    # 2. HYPERPARAMETER TUNING STAGE
    optuna_path = MODELS_METADATA_DIR / "optuna_results.json"
    tuning_results: dict[str, Any] = {}
    if mode in {"tune", "all"}:
        logger.info("--- Stage 2: Optuna Hyperparameter Tuning (3-fold StratifiedKFold on train split) ---")
        trials_override = {k: quick_trials for k in CANDIDATE_MODEL_NAMES} if quick_trials else None
        tuning_results = tune_all_models(
            X_train=split.X_train,
            y_train=split.y_train,
            numeric_cols=data.numeric_cols,
            categorical_cols=data.categorical_cols,
            output_path=optuna_path,
            trials_override=trials_override,
            force=force,
        )
    elif optuna_path.exists():
        with open(optuna_path, encoding="utf-8") as f:
            tuning_results = json.load(f)

    if mode in {"baseline", "tune"}:
        logger.info("Mode '%s' finished.", mode)
        return {"mode": mode, "baseline_metrics": baseline_metrics, "tuning_results": tuning_results}

    # 3. EVALUATE, CALIBRATE, COMPARE & EXPLAIN STAGE
    logger.info("--- Stage 3: Tuned Candidate Evaluation, Calibration, Comparison & SHAP ---")
    tuned_results = {}
    metrics_rows: list[dict[str, Any]] = []
    val_probs_map: dict[str, np.ndarray] = {}

    for model_name in CANDIDATE_MODEL_NAMES:
        X_tr_m = X_tr_scaled if model_name == "logistic_regression" else X_tr_unscaled
        X_val_m = X_val_scaled if model_name == "logistic_regression" else X_val_unscaled
        best_params = tuning_results.get(model_name, {}).get("best_params")

        res = fit_single_model(
            model_name=model_name,
            X_train_proc=X_tr_m,
            y_train=split.y_train,
            X_val_proc=X_val_m,
            y_val=split.y_val,
            custom_params=best_params,
            use_early_stopping=False,
        )
        save_candidate_model(res.model, model_name)
        tuned_results[model_name] = res
        val_probs_map[model_name] = res.val_probabilities

        m = compute_classification_metrics(split.y_val, res.val_probabilities, DEFAULT_THRESHOLD)
        m["model_name"] = model_name
        m["imbalance_strategy"] = res.imbalance_strategy
        m["train_duration_sec"] = res.train_duration_sec
        m["predict_duration_sec"] = res.predict_duration_sec
        metrics_rows.append(m)

    plot_evaluation_curves(split.y_val, val_probs_map, PHASE3_FIGURES_DIR, DEFAULT_THRESHOLD)
    comparison_df = build_comparison_table(metrics_rows)
    best_model_info = select_best_model(comparison_df)
    plot_model_comparison(comparison_df, PHASE3_FIGURES_DIR / "model_comparison.png")

    best_name = best_model_info["best_model_name"]
    best_res = tuned_results[best_name]
    best_X_tr = X_tr_scaled if best_res.uses_scaled_features else X_tr_unscaled
    best_X_val = X_val_scaled if best_res.uses_scaled_features else X_val_unscaled
    best_feature_names = feature_names_scaled if best_res.uses_scaled_features else feature_names_unscaled

    # Threshold optimization
    thr_df, thr_summary = analyze_thresholds(
        split.y_val,
        best_res.val_probabilities,
        cost_fn=COST_FALSE_NEGATIVE,
        cost_fp=COST_FALSE_POSITIVE,
    )
    thr_df.to_csv(PHASE3_REPORTS_DIR / "threshold_analysis.csv", index=False)
    plot_threshold_analysis(thr_df, thr_summary, PHASE3_FIGURES_DIR / "threshold_analysis.png", best_name)

    # Leakage-safe Probability Calibration
    cal_results = evaluate_probability_calibration(
        base_estimator=best_res.model,
        X_train_proc=best_X_tr,
        y_train=split.y_train,
        X_val_proc=best_X_val,
        y_val=split.y_val,
        uncalibrated_val_probs=best_res.val_probabilities,
        output_figure_path=PHASE3_FIGURES_DIR / "calibration_curves.png",
        model_name=best_name,
    )

    save_comparison_reports(
        comparison_df=comparison_df,
        best_model_info=best_model_info,
        threshold_summary=thr_summary,
        calibration_summary=cal_results,
        tuning_results=tuning_results,
        phase3_reports_dir=PHASE3_REPORTS_DIR,
    )

    # Feature importance
    fi_df = extract_model_feature_importance(best_res.model, best_feature_names, best_name)
    fi_df.to_csv(PHASE3_REPORTS_DIR / "feature_importance.csv", index=False)
    plot_top_feature_importance(fi_df, PHASE3_FIGURES_DIR / "feature_importance.png", top_n=20, model_name=best_name)

    # SHAP explainability on validation sample
    shap_df = generate_shap_explanations(
        model=best_res.model,
        model_name=best_name,
        X_val_proc=best_X_val,
        feature_names=best_feature_names,
        shap_figures_dir=PHASE3_SHAP_FIGURES_DIR,
        shap_summary_csv=PHASE3_REPORTS_DIR / "shap_summary.csv",
        sample_size=SHAP_SAMPLE_SIZE,
    )

    if mode == "evaluate":
        logger.info("Mode 'evaluate' finished.")
        return {"mode": mode, "best_model": best_model_info}

    # 4. FINAL RETRAINING ON COMPLETE LABELED DATA & TEST PREDICTIONS
    logger.info("--- Stage 4: Retraining Best Model (%s) on Full Training Data & Scoring Test ---", best_name)
    del X_tr_scaled, X_val_scaled, X_tr_unscaled, X_val_unscaled
    gc.collect()

    full_scale = best_name == "logistic_regression"
    final_preprocessor = build_preprocessing_pipeline(data.numeric_cols, data.categorical_cols, scale_numeric=full_scale)
    X_full_proc = final_preprocessor.fit_transform(data.X_train)
    X_test_proc = final_preprocessor.transform(data.X_test)

    best_tuned_params = tuning_results.get(best_name, {}).get("best_params")
    if best_tuned_params and best_name in {"xgboost", "lightgbm"}:
        best_tuned_params = dict(best_tuned_params)
        best_tuned_params["scale_pos_weight"] = compute_scale_pos_weight(data.y_train)

    final_res = fit_single_model(
        model_name=best_name,
        X_train_proc=X_full_proc,
        y_train=data.y_train,
        X_val_proc=None,
        y_val=None,
        custom_params=best_tuned_params,
        use_early_stopping=False,
    )

    test_probs = np.clip(final_res.model.predict_proba(X_test_proc)[:, 1], 0.0, 1.0)

    # Validate test predictions strictly
    if len(test_probs) != len(data.test_ids):
        raise ValueError(f"Test predictions length mismatch: {len(test_probs)} vs {len(data.test_ids)}")
    if np.isnan(test_probs).any() or np.isinf(test_probs).any():
        raise ValueError("Test predictions contain NaN or Inf values.")
    if data.test_ids.duplicated().any():
        raise ValueError("Duplicate SK_ID_CURR in test_ids.")

    test_pred_df = pd.DataFrame({
        "SK_ID_CURR": data.test_ids.to_numpy(),
        "TARGET_PROBABILITY": np.round(test_probs, 6),
    })
    test_pred_path = PHASE3_REPORTS_DIR / "test_predictions.csv"
    test_pred_df.to_csv(test_pred_path, index=False)
    logger.info("Saved %d test predictions to %s", len(test_pred_df), test_pred_path)

    # Serialize best model bundle & versioned registry
    training_config = {
        "random_state": RANDOM_STATE,
        "validation_split_ratio": split.metadata["val_size_ratio"],
        "optuna_trials_config": OPTUNA_TRIALS,
        "selected_model": best_name,
        "best_hyperparameters": best_tuned_params or final_res.params,
        "imbalance_strategy": final_res.imbalance_strategy,
    }
    save_best_model_bundle(
        preprocessor=final_preprocessor,
        model=final_res.model,
        model_name=best_name,
        feature_names=list(data.X_train.columns),
        threshold_config=thr_summary,
        model_metadata={
            "validation_metrics": best_model_info["winner_metrics"],
            "calibration_recommended": cal_results["recommended_calibration"],
            "dataset_metadata": data.metadata,
        },
        training_config=training_config,
    )

    total_duration = round(time.perf_counter() - pipeline_start, 2)
    training_metadata = {
        "project": "ArthNirikshan AI",
        "phase": "Phase 3: ML Model Development & Evaluation",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_duration_seconds": total_duration,
        "data_metadata": data.metadata,
        "split_metadata": split.metadata,
        "best_model": best_model_info,
        "top_10_shap_features": shap_df.head(10).to_dict(orient="records"),
        "test_predictions_summary": {
            "rows": int(len(test_pred_df)),
            "min_prob": float(test_pred_df["TARGET_PROBABILITY"].min()),
            "mean_prob": float(test_pred_df["TARGET_PROBABILITY"].mean()),
            "max_prob": float(test_pred_df["TARGET_PROBABILITY"].max()),
        },
    }
    with open(PHASE3_REPORTS_DIR / "training_metadata.json", "w", encoding="utf-8") as f:
        json.dump(training_metadata, f, indent=2)

    logger.info("Phase 3 complete in %.2fs.", total_duration)
    return training_metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ArthNirikshan AI Phase 3 modeling pipeline.")
    parser.add_argument(
        "--mode",
        choices=["baseline", "tune", "evaluate", "final", "all"],
        default="all",
        help="Execution stage(s) to run.",
    )
    parser.add_argument("--force", action="store_true", help="Re-run Optuna tuning ignoring cached study results.")
    parser.add_argument("--quick-trials", type=int, default=None, help="Override Optuna trial count for quick testing.")
    args = parser.parse_args()
    run_phase3(mode=args.mode, force=args.force, quick_trials=args.quick_trials)


if __name__ == "__main__":
    main()
