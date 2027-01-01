"""Automated tests for Phase 5 Responsible AI, Drift Detection, Monitoring, and Feature Coverage."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "ml-project" / "src"
ML_DIR = REPO_ROOT / "backend" / "ml-service"
for p in [str(SRC_DIR), str(ML_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from modeling.fairness_audit import compute_group_fairness_metrics
from app.monitoring.drift_detector import classify_drift_level, compute_psi, evaluate_drift
from app.monitoring.metrics_tracker import MonitoringTracker
from app.schemas.prediction import ApplicantFormInput, PredictionRequest
from app.services.feature_mapper import map_request_to_dataframe


def test_fairness_group_metrics_and_small_group_skipping():
    rng = np.random.default_rng(42)
    df = pd.DataFrame({
        "GROUP": ["A"] * 60 + ["B"] * 60 + ["TINY"] * 10,
        "y_true": np.concatenate([rng.integers(0, 2, 60), rng.integers(0, 2, 60), np.zeros(10, dtype=int)]),
        "y_prob": rng.uniform(0.1, 0.9, 130),
    })
    tbl, summary = compute_group_fairness_metrics(df, "GROUP", min_group_size=50)
    assert len(tbl) == 2
    assert any("TINY" in s for s in summary["skipped_small_groups"])
    assert "demographic_parity_diff" in summary
    assert "equal_opportunity_diff" in summary
    assert "equalized_odds_diff" in summary


def test_psi_and_drift_detection():
    expected = np.array([100, 100, 100, 100, 100])
    stable_actual = np.array([98, 102, 100, 99, 101])
    drifted_actual = np.array([400, 50, 25, 15, 10])

    psi_stable = compute_psi(expected, stable_actual)
    psi_drift = compute_psi(expected, drifted_actual)
    assert classify_drift_level(psi_stable) == "Stable"
    assert classify_drift_level(psi_drift) == "Significant Drift"

    baseline = {
        "numeric_features": {
            "AMT_INCOME_TOTAL": {
                "bin_edges": ["-inf", 50000.0, 100000.0, 200000.0, "inf"],
                "expected_counts": [250, 250, 250, 250],
                "missing_rate": 0.0,
                "sample_values": list(np.linspace(20000, 300000, 200)),
            }
        },
        "categorical_features": {
            "CODE_GENDER": {"proportions": {"F": 0.65, "M": 0.35}, "missing_rate": 0.0}
        },
    }
    cur_df = pd.DataFrame({
        "AMT_INCOME_TOTAL": np.linspace(30000, 250000, 100),
        "CODE_GENDER": ["F"] * 65 + ["M"] * 35,
    })
    res = evaluate_drift(cur_df, baseline)
    assert res["overall_drift_status"] in {"Stable", "Warning", "Significant Drift"}
    assert len(res["features"]) == 2


def test_monitoring_tracker_aggregates():
    tracker = MonitoringTracker(max_history=50)
    tracker.record_success(40.0, 0.20, "Lower Estimated Risk", 0.16, True)
    tracker.record_success(80.0, 0.60, "Elevated Estimated Risk", 0.16, False)
    tracker.record_failure(10.0)

    summary = tracker.get_summary("lightgbm", "v1.0.0")
    assert summary["request_count"] == 3
    assert summary["successful_predictions"] == 2
    assert summary["failed_predictions"] == 1
    assert summary["explanation_success_rate"] == pytest.approx(0.5)
    assert summary["p95_latency_ms"] >= 40.0


def test_feature_mapper_coverage_categories():
    expected = [f"FEAT_{i}" for i in range(100)] + ["AGE_YEARS", "AMT_INCOME_TOTAL", "AMT_CREDIT", "AMT_ANNUITY"]
    req = PredictionRequest(
        assessment_reference="ASM-COV-1",
        applicant_form=ApplicantFormInput(
            age_years=30,
            code_gender="F",
            amt_income_total=100000,
            amt_credit=200000,
            amt_annuity=12000,
        ),
    )
    _, cov = map_request_to_dataframe(req, expected)
    assert cov["coverage_category"] == "Limited Feature Coverage"
    assert cov["reliability_warning"] is not None
    assert "Credit Bureau History" in cov["missing_historical_groups"]
