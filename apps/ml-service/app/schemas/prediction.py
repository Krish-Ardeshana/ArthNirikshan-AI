"""Pydantic request and response schemas for ML inference."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class ApplicantFormInput(BaseModel):
    """Structured 7-section applicant assessment form input."""

    # 1. Personal Information
    age_years: float = Field(..., ge=18, le=100, description="Applicant age in years")
    code_gender: str = Field(..., description="Gender (M / F)")
    name_education_type: str = Field(default="Secondary / secondary special", description="Education level")

    # 2. Employment Information
    is_employed: bool = Field(default=True, description="Whether applicant is currently employed")
    employment_years: float = Field(default=0.0, ge=0, le=70, description="Years in current employment")
    name_income_type: str = Field(default="Working", description="Income source type")
    occupation_type: str | None = Field(default=None, description="Occupation category")

    # 3. Income Information
    amt_income_total: float = Field(..., gt=0, description="Annual total income")

    # 4. Loan Information
    name_contract_type: str = Field(default="Cash loans", description="Loan contract type")
    amt_credit: float = Field(..., gt=0, description="Requested loan credit amount")
    amt_annuity: float = Field(..., gt=0, description="Annualized loan annuity payment")
    amt_goods_price: float | None = Field(default=None, gt=0, description="Price of goods being financed")

    # 5. Existing Financial Obligations / External Scores
    ext_source_1: float | None = Field(default=None, ge=0.0, le=1.0)
    ext_source_2: float | None = Field(default=None, ge=0.0, le=1.0)
    ext_source_3: float | None = Field(default=None, ge=0.0, le=1.0)

    # 6. Family & Household Information
    name_family_status: str = Field(default="Married", description="Marital / family status")
    cnt_children: int = Field(default=0, ge=0, le=20)
    cnt_fam_members: float = Field(default=1.0, ge=1, le=25)

    # 7. Property & Asset Information
    flag_own_car: str = Field(default="N", description="Owns a car (Y/N)")
    own_car_age: float | None = Field(default=None, ge=0, le=80)
    flag_own_realty: str = Field(default="Y", description="Owns real estate (Y/N)")
    name_housing_type: str = Field(default="House / apartment", description="Housing type")

    @field_validator("code_gender")
    @classmethod
    def validate_gender(cls, v: str) -> str:
        val = v.strip().upper()
        if val not in {"M", "F", "XNA"}:
            raise ValueError("code_gender must be 'M', 'F', or 'XNA'")
        return val


class PredictionRequest(BaseModel):
    """Prediction request supporting either structured applicant_form or raw Home Credit feature dict."""

    assessment_reference: str = Field(..., min_length=3, max_length=64)
    applicant_form: ApplicantFormInput | None = None
    raw_features: dict[str, Any] | None = None
    metadata: dict[str, Any] | None = None

    @field_validator("raw_features")
    @classmethod
    def validate_non_empty_raw(cls, v: dict[str, Any] | None) -> dict[str, Any] | None:
        if v is not None and len(v) == 0:
            raise ValueError("raw_features cannot be an empty dictionary")
        return v


class BatchPredictionRequest(BaseModel):
    """Batch prediction request (bounded to 100 items per call)."""

    items: list[PredictionRequest] = Field(..., min_length=1, max_length=100)


class FeatureContribution(BaseModel):
    """Single SHAP feature contribution item."""

    feature_name: str
    description: str
    contribution: float
    direction: str


class PredictionResponse(BaseModel):
    """Structured ML prediction response."""

    success: bool
    assessment_reference: str
    model_version: str
    model_name: str
    prediction_probability: float
    risk_category: str
    decision_threshold: float
    explanation_status: str
    explanation: list[FeatureContribution]
    feature_coverage: dict[str, Any]
    disclaimer: str
