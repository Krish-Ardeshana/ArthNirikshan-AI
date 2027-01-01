"""Automated tests for ArthNirikshan AI FastAPI ML Service."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ML_SERVICE_ROOT = Path(__file__).resolve().parent.parent
if str(ML_SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(ML_SERVICE_ROOT))

os.environ["ML_SERVICE_SECRET"] = "test-ml-secret-key"

from app.core.config import settings  # noqa: E402
settings.ML_SERVICE_SECRET = "test-ml-secret-key"

from app.main import app  # noqa: E402
from app.services.model_service import model_service  # noqa: E402

AUTH_HEADERS = {"X-ML-Service-Key": "test-ml-secret-key"}


def test_health_and_auth_and_model_info():
    with TestClient(app) as client:
        res = client.get("/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "healthy"
        assert body["model_loaded"] is True
        assert body["model_name"] == "lightgbm"

        # Unauthenticated /model/info must fail
        unauth = client.get("/model/info")
        assert unauth.status_code == 401

        info = client.get("/model/info", headers=AUTH_HEADERS)
        assert info.status_code == 200
        assert info.json()["expected_feature_count"] == 220


def test_valid_applicant_form_prediction_and_shap():
    payload = {
        "assessment_reference": "ASM-TEST-001",
        "applicant_form": {
            "age_years": 34,
            "code_gender": "F",
            "name_education_type": "Higher education",
            "is_employed": True,
            "employment_years": 5.5,
            "name_income_type": "Working",
            "amt_income_total": 180000.0,
            "name_contract_type": "Cash loans",
            "amt_credit": 450000.0,
            "amt_annuity": 25000.0,
            "amt_goods_price": 450000.0,
            "ext_source_2": 0.65,
            "ext_source_3": 0.58,
            "name_family_status": "Married",
            "cnt_children": 1,
            "cnt_fam_members": 3.0,
            "flag_own_car": "Y",
            "own_car_age": 4.0,
            "flag_own_realty": "Y",
            "name_housing_type": "House / apartment",
        },
    }
    with TestClient(app) as client:
        res = client.post("/predict", json=payload, headers=AUTH_HEADERS)
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert 0.0 <= data["prediction_probability"] <= 1.0
        assert data["risk_category"] in {
            "Lower Estimated Risk",
            "Moderate Estimated Risk",
            "Elevated Estimated Risk",
            "Higher Estimated Risk",
        }
        assert data["explanation_status"] == "available"
        assert len(data["explanation"]) > 0
        assert data["feature_coverage"]["mode"] == "applicant_form"


def test_invalid_inputs_and_unexpected_features():
    with TestClient(app) as client:
        # Invalid negative income
        bad_income = {
            "assessment_reference": "ASM-BAD-01",
            "applicant_form": {
                "age_years": 30,
                "code_gender": "M",
                "amt_income_total": -500,
                "amt_credit": 100000,
                "amt_annuity": 5000,
            },
        }
        assert client.post("/predict", json=bad_income, headers=AUTH_HEADERS).status_code == 422

        # Unexpected feature name in raw_features
        bad_raw = {
            "assessment_reference": "ASM-BAD-02",
            "raw_features": {"NON_EXISTENT_FEATURE_XYZ": 123},
        }
        assert client.post("/predict", json=bad_raw, headers=AUTH_HEADERS).status_code == 422

        # Missing both applicant_form and raw_features
        empty_req = {"assessment_reference": "ASM-BAD-03"}
        assert client.post("/predict", json=empty_req, headers=AUTH_HEADERS).status_code == 422


def test_explanation_failure_graceful_fallback(monkeypatch):
    with TestClient(app) as client:
        monkeypatch.setattr(
            model_service.shap_service,
            "explain_single",
            lambda *args, **kwargs: ("unavailable", []),
        )
        payload = {
            "assessment_reference": "ASM-SHAP-FALLBACK",
            "applicant_form": {
                "age_years": 40,
                "code_gender": "M",
                "amt_income_total": 120000,
                "amt_credit": 300000,
                "amt_annuity": 18000,
            },
        }
        res = client.post("/predict", json=payload, headers=AUTH_HEADERS)
        assert res.status_code == 200
        data = res.json()
        assert data["explanation_status"] == "unavailable"
        assert data["explanation"] == []
        assert 0.0 <= data["prediction_probability"] <= 1.0
