"""Feature mapping layer between applicant form / raw records and Phase 3 220-feature contract."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.schemas.prediction import ApplicantFormInput, PredictionRequest

DAYS_EMPLOYED_SENTINEL = 365243


def _safe_div(num: float | None, den: float | None) -> float:
    if num is None or den is None or den == 0 or not np.isfinite(num) or not np.isfinite(den):
        return np.nan
    return float(num / den)


def map_request_to_dataframe(
    request: PredictionRequest,
    expected_features: list[str],
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Map PredictionRequest into a 1-row DataFrame matching expected_features order.

    Unprovided historical auxiliary features are preserved as np.nan (never silently zero-filled)
    so the fitted Phase 3 preprocessor handles them consistently with training medians.
    """
    if request.applicant_form is None and request.raw_features is None:
        raise ValueError("Either 'applicant_form' or 'raw_features' must be provided.")

    row: dict[str, Any] = {col: np.nan for col in expected_features}
    provided_keys: set[str] = set()

    if request.raw_features is not None:
        unexpected = set(request.raw_features.keys()) - set(expected_features) - {"SK_ID_CURR", "TARGET"}
        if unexpected:
            raise ValueError(f"Unexpected feature names in raw_features: {sorted(unexpected)[:10]}")
        for col in expected_features:
            if col in request.raw_features:
                row[col] = request.raw_features[col]
                if request.raw_features[col] is not None:
                    provided_keys.add(col)
        mode = "historical_record"
    else:
        form: ApplicantFormInput = request.applicant_form  # type: ignore[assignment]
        mode = "applicant_form"

        days_birth = -float(form.age_years) * 365.25
        if form.is_employed:
            days_employed = -float(form.employment_years) * 365.25
            emp_anomaly = 0
            emp_years = float(form.employment_years)
        else:
            days_employed = float(DAYS_EMPLOYED_SENTINEL)
            emp_anomaly = 1
            emp_years = np.nan

        goods_price = form.amt_goods_price if form.amt_goods_price is not None else form.amt_credit

        ext_vals = [v for v in [form.ext_source_1, form.ext_source_2, form.ext_source_3] if v is not None]
        ext_mean = float(np.mean(ext_vals)) if ext_vals else np.nan
        ext_min = float(np.min(ext_vals)) if ext_vals else np.nan
        ext_max = float(np.max(ext_vals)) if ext_vals else np.nan
        ext_std = float(np.std(ext_vals, ddof=1)) if len(ext_vals) >= 2 else np.nan
        ext_missing = 3 - len(ext_vals)

        mapped: dict[str, Any] = {
            "NAME_CONTRACT_TYPE": form.name_contract_type,
            "CODE_GENDER": form.code_gender,
            "FLAG_OWN_CAR": form.flag_own_car.upper(),
            "FLAG_OWN_REALTY": form.flag_own_realty.upper(),
            "CNT_CHILDREN": form.cnt_children,
            "AMT_INCOME_TOTAL": form.amt_income_total,
            "AMT_CREDIT": form.amt_credit,
            "AMT_ANNUITY": form.amt_annuity,
            "AMT_GOODS_PRICE": goods_price,
            "NAME_INCOME_TYPE": form.name_income_type,
            "NAME_EDUCATION_TYPE": form.name_education_type,
            "NAME_FAMILY_STATUS": form.name_family_status,
            "NAME_HOUSING_TYPE": form.name_housing_type,
            "DAYS_BIRTH": days_birth,
            "DAYS_EMPLOYED": days_employed,
            "OWN_CAR_AGE": form.own_car_age if form.own_car_age is not None else np.nan,
            "OCCUPATION_TYPE": form.occupation_type if form.occupation_type else np.nan,
            "CNT_FAM_MEMBERS": form.cnt_fam_members,
            "EXT_SOURCE_1": form.ext_source_1 if form.ext_source_1 is not None else np.nan,
            "EXT_SOURCE_2": form.ext_source_2 if form.ext_source_2 is not None else np.nan,
            "EXT_SOURCE_3": form.ext_source_3 if form.ext_source_3 is not None else np.nan,
            "EMPLOYMENT_DAYS_ANOMALY": emp_anomaly,
            "EMPLOYMENT_YEARS": emp_years,
            "AGE_YEARS": float(form.age_years),
            "EMPLOYMENT_TO_AGE_RATIO": _safe_div(emp_years, float(form.age_years)),
            "CREDIT_TO_INCOME": _safe_div(form.amt_credit, form.amt_income_total),
            "ANNUITY_TO_INCOME": _safe_div(form.amt_annuity, form.amt_income_total),
            "GOODS_PRICE_TO_CREDIT": _safe_div(goods_price, form.amt_credit),
            "CREDIT_TO_EMPLOYMENT": _safe_div(form.amt_credit, emp_years),
            "INCOME_PER_PERSON": _safe_div(form.amt_income_total, form.cnt_fam_members),
            "CREDIT_PER_PERSON": _safe_div(form.amt_credit, form.cnt_fam_members),
            "ANNUITY_PER_PERSON": _safe_div(form.amt_annuity, form.cnt_fam_members),
            "EXT_SOURCE_MEAN": ext_mean,
            "EXT_SOURCE_MIN": ext_min,
            "EXT_SOURCE_MAX": ext_max,
            "EXT_SOURCE_STD": ext_std,
            "EXT_SOURCE_MISSING_COUNT": ext_missing,
        }

        for k, v in mapped.items():
            if k in row:
                row[k] = v
                if v is not None and not (isinstance(v, float) and np.isnan(v)):
                    provided_keys.add(k)

    df = pd.DataFrame([row], columns=expected_features)
    provided_count = len(provided_keys)
    total_count = len(expected_features)
    coverage_ratio = round(provided_count / max(total_count, 1), 4)

    if coverage_ratio >= 0.70:
        coverage_category = "High Feature Coverage"
        reliability_warning = None
    elif coverage_ratio >= 0.35:
        coverage_category = "Moderate Feature Coverage"
        reliability_warning = (
            "Moderate historical feature coverage: some credit bureau or payment-history features were "
            "median-imputed, which may reduce precision compared to complete credit files."
        )
    else:
        coverage_category = "Limited Feature Coverage"
        reliability_warning = (
            "Some historical credit and repayment information was unavailable. "
            "The prediction may be less representative of applicants with complete credit histories."
        )

    missing_historical_groups = []
    if not any(k.startswith("BUREAU_") or k.startswith("BB_") for k in provided_keys):
        missing_historical_groups.append("Credit Bureau History")
    if not any(k.startswith("PREV_") for k in provided_keys):
        missing_historical_groups.append("Previous Applications")
    if not any(k.startswith("INSTALLMENT_") for k in provided_keys):
        missing_historical_groups.append("Installment Payments")
    if not any(k.startswith("POS_") for k in provided_keys):
        missing_historical_groups.append("POS Cash Balance")
    if not any(k.startswith("CC_") for k in provided_keys):
        missing_historical_groups.append("Credit Card Balance")

    coverage = {
        "mode": mode,
        "provided_features_count": provided_count,
        "imputed_features_count": total_count - provided_count,
        "total_model_features": total_count,
        "coverage_ratio": coverage_ratio,
        "coverage_category": coverage_category,
        "reliability_warning": reliability_warning,
        "missing_historical_groups": missing_historical_groups,
        "note": (
            "Unprovided historical bureau/payment-history features are imputed using Phase 3 training medians."
            if mode == "applicant_form"
            else "Historical feature record evaluated directly."
        ),
    }
    return df, coverage
