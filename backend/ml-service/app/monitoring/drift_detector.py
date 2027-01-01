"""Statistical data drift detection (PSI, KS, Chi-square, missingness) against Phase 3 reference."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

PSI_WARNING_THRESHOLD = 0.10
PSI_CRITICAL_THRESHOLD = 0.25
KS_PVALUE_THRESHOLD = 0.01

MONITORED_NUMERIC_FEATURES = [
    "AMT_INCOME_TOTAL",
    "AMT_CREDIT",
    "AMT_ANNUITY",
    "AGE_YEARS",
    "EMPLOYMENT_YEARS",
    "EXT_SOURCE_MEAN",
    "CREDIT_TO_INCOME",
    "ANNUITY_TO_INCOME",
]

MONITORED_CATEGORICAL_FEATURES = [
    "NAME_CONTRACT_TYPE",
    "CODE_GENDER",
    "NAME_INCOME_TYPE",
    "NAME_EDUCATION_TYPE",
    "NAME_FAMILY_STATUS",
]


def compute_psi(expected_counts: np.ndarray, actual_counts: np.ndarray, eps: float = 1e-6) -> float:
    """Compute Population Stability Index between expected and actual bin counts."""
    exp_pct = np.maximum(expected_counts / max(expected_counts.sum(), 1), eps)
    act_pct = np.maximum(actual_counts / max(actual_counts.sum(), 1), eps)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


def classify_drift_level(psi_value: float) -> str:
    """Classify PSI into configurable alert levels."""
    if psi_value >= PSI_CRITICAL_THRESHOLD:
        return "Significant Drift"
    if psi_value >= PSI_WARNING_THRESHOLD:
        return "Warning"
    return "Stable"


def build_reference_baseline(train_parquet_path: Path, sample_size: int = 50_000, seed: int = 42) -> dict[str, Any]:
    """Extract quantile bin edges, categorical proportions, and missing rates from Phase 3 training data."""
    df = pd.read_parquet(train_parquet_path, engine="pyarrow")
    if len(df) > sample_size:
        df = df.sample(n=sample_size, random_state=seed)

    numeric_refs: dict[str, Any] = {}
    for col in MONITORED_NUMERIC_FEATURES:
        if col not in df.columns:
            continue
        series = df[col].dropna().to_numpy(dtype=float)
        if len(series) < 20:
            continue
        edges = np.unique(np.quantile(series, np.linspace(0, 1, 11)))
        if len(edges) < 3:
            continue
        edges[0] = -np.inf
        edges[-1] = np.inf
        counts, _ = np.histogram(series, bins=edges)
        numeric_refs[col] = {
            "bin_edges": [float(x) if np.isfinite(x) else ("-inf" if x < 0 else "inf") for x in edges],
            "expected_counts": [int(c) for c in counts],
            "missing_rate": round(float(df[col].isna().mean()), 6),
            "mean": round(float(np.mean(series)), 4),
            "std": round(float(np.std(series)), 4),
            "sample_values": [round(float(v), 4) for v in series[:2000]],
        }

    cat_refs: dict[str, Any] = {}
    for col in MONITORED_CATEGORICAL_FEATURES:
        if col not in df.columns:
            continue
        vc = df[col].fillna("MISSING").astype(str).value_counts(normalize=True)
        cat_refs[col] = {
            "proportions": {str(k): round(float(v), 6) for k, v in vc.items()},
            "missing_rate": round(float(df[col].isna().mean()), 6),
        }

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "reference_rows_sampled": int(len(df)),
        "thresholds": {
            "psi_warning": PSI_WARNING_THRESHOLD,
            "psi_significant_drift": PSI_CRITICAL_THRESHOLD,
            "ks_pvalue_alpha": KS_PVALUE_THRESHOLD,
        },
        "numeric_features": numeric_refs,
        "categorical_features": cat_refs,
    }


def evaluate_drift(current_df: pd.DataFrame, baseline: dict[str, Any]) -> dict[str, Any]:
    """Compare incoming production DataFrame against saved Phase 3 reference baseline."""
    feature_results: list[dict[str, Any]] = []

    for col, ref in baseline.get("numeric_features", {}).items():
        if col not in current_df.columns:
            continue
        cur_series = current_df[col].dropna().to_numpy(dtype=float)
        cur_missing = float(current_df[col].isna().mean())
        if len(cur_series) == 0:
            feature_results.append({
                "feature": col,
                "type": "numeric",
                "psi": None,
                "ks_pvalue": None,
                "missing_rate_diff": round(cur_missing - ref["missing_rate"], 4),
                "status": "Significant Drift" if abs(cur_missing - ref["missing_rate"]) > 0.25 else "Stable",
            })
            continue

        edges = np.array([-np.inf if x == "-inf" else (np.inf if x == "inf" else float(x)) for x in ref["bin_edges"]])
        act_counts, _ = np.histogram(cur_series, bins=edges)
        exp_counts = np.array(ref["expected_counts"], dtype=float)
        psi_val = compute_psi(exp_counts, act_counts)
        _, ks_pval = stats.ks_2samp(np.array(ref["sample_values"], dtype=float), cur_series)

        feature_results.append({
            "feature": col,
            "type": "numeric",
            "psi": round(psi_val, 4),
            "ks_pvalue": round(float(ks_pval), 6),
            "missing_rate_diff": round(cur_missing - ref["missing_rate"], 4),
            "status": classify_drift_level(psi_val),
        })

    for col, ref in baseline.get("categorical_features", {}).items():
        if col not in current_df.columns or len(current_df) == 0:
            continue
        cur_vc = current_df[col].fillna("MISSING").astype(str).value_counts(normalize=True)
        cats = sorted(set(ref["proportions"].keys()) | set(cur_vc.index))
        exp_p = np.array([max(ref["proportions"].get(c, 0.0), 1e-6) for c in cats])
        act_p = np.array([max(float(cur_vc.get(c, 0.0)), 1e-6) for c in cats])
        exp_p /= exp_p.sum()
        act_p /= act_p.sum()
        psi_val = float(np.sum((act_p - exp_p) * np.log(act_p / exp_p)))
        _, chi_pval = stats.chisquare(f_obs=act_p * len(current_df), f_exp=exp_p * len(current_df))

        feature_results.append({
            "feature": col,
            "type": "categorical",
            "psi": round(psi_val, 4),
            "chi2_pvalue": round(float(chi_pval), 6),
            "missing_rate_diff": round(float(current_df[col].isna().mean()) - ref["missing_rate"], 4),
            "status": classify_drift_level(psi_val),
        })

    statuses = [r["status"] for r in feature_results]
    overall = "Significant Drift" if "Significant Drift" in statuses else ("Warning" if "Warning" in statuses else "Stable")

    return {
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "sample_size": int(len(current_df)),
        "overall_drift_status": overall,
        "features": feature_results,
        "governance_note": (
            "Input data drift does not automatically imply model accuracy degradation; "
            "ground-truth labeled outcomes are required to verify performance changes."
        ),
    }


def generate_drift_baseline_reports() -> dict[str, Any]:
    """Generate ml-project/reports/phase5/drift_baseline.json and drift_monitoring_report.md."""
    repo_root = Path(__file__).resolve().parent.parent.parent.parent.parent
    src_dir = repo_root / "ml-project" / "src"
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))

    train_pq = repo_root / "ml-project" / "data" / "processed" / "train_final.parquet"
    out_dir = repo_root / "ml-project" / "reports" / "phase5"
    out_dir.mkdir(parents=True, exist_ok=True)

    baseline = build_reference_baseline(train_pq)
    with open(out_dir / "drift_baseline.json", "w", encoding="utf-8") as f:
        json.dump(baseline, f, indent=2)

    lines = [
        "# ArthNirikshan AI — Phase 5 Data Drift Baseline & Monitoring Report",
        "",
        f"- **Reference Dataset:** `data/processed/train_final.parquet` ({baseline['reference_rows_sampled']:,} sampled rows)",
        f"- **PSI Thresholds:** Stable (`< {PSI_WARNING_THRESHOLD}`), Warning (`{PSI_WARNING_THRESHOLD}–{PSI_CRITICAL_THRESHOLD}`), Significant Drift (`>= {PSI_CRITICAL_THRESHOLD}`)",
        "",
        "## Monitored Numeric Reference Features",
        "| Feature | Mean | Std | Missing Rate |",
        "|---|---:|---:|---:|",
    ]
    for col, info in baseline["numeric_features"].items():
        lines.append(f"| {col} | {info['mean']:.4f} | {info['std']:.4f} | {info['missing_rate']:.4f} |")

    lines.extend([
        "",
        "## Governance Distinction",
        "- **Input Data Drift:** Shift in applicant feature distributions (PSI / KS / Chi-square).",
        "- **Prediction Drift:** Shift in predicted default probability distribution.",
        "- **Actual Performance Degradation:** Requires labeled ground-truth repayment outcomes (cannot be inferred from input drift alone).",
    ])
    (out_dir / "drift_monitoring_report.md").write_text("\n".join(lines), encoding="utf-8")
    return baseline


if __name__ == "__main__":
    generate_drift_baseline_reports()
