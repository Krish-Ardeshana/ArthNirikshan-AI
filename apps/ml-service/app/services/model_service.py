"""Startup model loading and inference service for ArthNirikshan AI."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import sys
import time
from typing import Any

import joblib
import numpy as np

from app.core.config import settings
from app.explainability.shap_service import ShapExplainerService
from app.monitoring.metrics_tracker import monitoring_tracker
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.feature_mapper import map_request_to_dataframe

logger = logging.getLogger("arthnirikshan.ml.model_service")

DISCLAIMER_TEXT = (
    "This is a model-generated statistical risk estimate, not an automated lending decision. "
    "SHAP contributions reflect associative patterns rather than causal relationships."
)


class ModelService:
    """Singleton service holding the loaded Phase 3 model pipeline and metadata."""

    def __init__(self) -> None:
        self.pipeline: Any = None
        self.metadata: dict[str, Any] = {}
        self.expected_features: list[str] = []
        self.threshold_config: dict[str, Any] = {}
        self.decision_threshold: float = 0.50
        self.shap_service: ShapExplainerService | None = None
        self.model_sha256: str | None = None
        self.is_loaded: bool = False

    def load(self) -> None:
        """Load Phase 3 model artifacts once at startup."""
        src_str = str(settings.SRC_ROOT_PATH)
        if src_str not in sys.path:
            sys.path.insert(0, src_str)

        for required_path in [
            settings.ML_MODEL_PATH,
            settings.MODEL_METADATA_PATH,
            settings.FEATURE_NAMES_PATH,
            settings.THRESHOLD_CONFIG_PATH,
        ]:
            if not required_path.exists():
                raise FileNotFoundError(f"Required Phase 3 artifact missing: {required_path}")

        self.model_sha256 = hashlib.sha256(settings.ML_MODEL_PATH.read_bytes()).hexdigest()
        expected_sha = os.getenv("MODEL_SHA256", "").strip().lower()
        if expected_sha and expected_sha != self.model_sha256.lower():
            raise RuntimeError("Model artifact SHA-256 checksum mismatch! Refusing to load.")

        self.pipeline = joblib.load(settings.ML_MODEL_PATH)
        with open(settings.MODEL_METADATA_PATH, encoding="utf-8") as f:
            self.metadata = json.load(f)
        with open(settings.FEATURE_NAMES_PATH, encoding="utf-8") as f:
            self.expected_features = json.load(f)["input_features"]
        with open(settings.THRESHOLD_CONFIG_PATH, encoding="utf-8") as f:
            self.threshold_config = json.load(f)

        self.decision_threshold = float(
            self.threshold_config.get("cost_sensitive", {}).get("threshold", 0.50)
        )
        self.shap_service = ShapExplainerService(self.pipeline, settings.FEATURE_DICTIONARY_PATH)
        self.is_loaded = True

        logger.info(
            "Loaded Phase 3 model '%s' (%s) expecting %d features.",
            self.metadata.get("model_name"),
            self.metadata.get("model_version"),
            len(self.expected_features),
        )

    def classify_risk(self, probability: float) -> str:
        """Map predicted probability to configurable risk category."""
        if probability < settings.RISK_LOW_MAX:
            return "Lower Estimated Risk"
        if probability < settings.RISK_MODERATE_MAX:
            return "Moderate Estimated Risk"
        if probability < settings.RISK_ELEVATED_MAX:
            return "Elevated Estimated Risk"
        return "Higher Estimated Risk"

    def predict(self, request: PredictionRequest) -> PredictionResponse:
        """Validate features, run predict_proba, classify risk, and compute SHAP explanation."""
        if not self.is_loaded or self.pipeline is None:
            raise RuntimeError("Model artifacts are not loaded.")

        t0 = time.perf_counter()
        try:
            row_df, coverage = map_request_to_dataframe(request, self.expected_features)
            prob = float(np.clip(self.pipeline.predict_proba(row_df)[:, 1][0], 0.0, 1.0))
            risk_category = self.classify_risk(prob)

            if self.shap_service is not None:
                exp_status, explanation = self.shap_service.explain_single(row_df, top_k=8)
            else:
                exp_status, explanation = "unavailable", []

            latency_ms = (time.perf_counter() - t0) * 1000.0
            monitoring_tracker.record_success(
                latency_ms=latency_ms,
                probability=prob,
                risk_category=risk_category,
                coverage_ratio=coverage["coverage_ratio"],
                explanation_available=(exp_status == "available"),
            )

            return PredictionResponse(
                success=True,
                assessment_reference=request.assessment_reference,
                model_version=str(self.metadata.get("model_version", "unknown")),
                model_name=str(self.metadata.get("model_name", "unknown")),
                prediction_probability=round(prob, 6),
                risk_category=risk_category,
                decision_threshold=self.decision_threshold,
                explanation_status=exp_status,
                explanation=explanation,
                feature_coverage=coverage,
                disclaimer=DISCLAIMER_TEXT,
            )
        except Exception:
            monitoring_tracker.record_failure((time.perf_counter() - t0) * 1000.0)
            raise


model_service = ModelService()
