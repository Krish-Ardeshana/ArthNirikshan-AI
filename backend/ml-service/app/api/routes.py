"""FastAPI routes for ArthNirikshan AI ML Service."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.security import verify_ml_service_key
from app.monitoring.metrics_tracker import monitoring_tracker
from app.schemas.prediction import BatchPredictionRequest, PredictionRequest, PredictionResponse
from app.services.model_service import model_service

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, object]:
    """Public health check endpoint."""
    return {
        "status": "healthy" if model_service.is_loaded else "degraded",
        "model_loaded": model_service.is_loaded,
        "model_name": model_service.metadata.get("model_name"),
        "model_version": model_service.metadata.get("model_version"),
    }


@router.get("/health/ready")
def readiness_check(response: Response) -> dict[str, object]:
    """Readiness probe returning 503 if model artifacts are not loaded."""
    if not model_service.is_loaded:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"ready": False, "reason": "Model artifacts not loaded"}
    return {
        "ready": True,
        "model_name": model_service.metadata.get("model_name"),
        "model_version": model_service.metadata.get("model_version"),
        "model_sha256_prefix": (model_service.model_sha256 or "")[:12],
    }


@router.get("/model/info", dependencies=[Depends(verify_ml_service_key)])
def get_model_info() -> dict[str, object]:
    """Return loaded model version, validation metrics, and feature count."""
    if not model_service.is_loaded:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Model not loaded.")
    return {
        "model_name": model_service.metadata.get("model_name"),
        "model_version": model_service.metadata.get("model_version"),
        "expected_feature_count": len(model_service.expected_features),
        "decision_threshold": model_service.decision_threshold,
        "validation_metrics": model_service.metadata.get("validation_metrics", {}),
        "calibration_recommended": model_service.metadata.get("calibration_recommended"),
    }


@router.post("/predict", response_model=PredictionResponse, dependencies=[Depends(verify_ml_service_key)])
def predict_single(request: PredictionRequest) -> PredictionResponse:
    """Run credit-risk inference for a single applicant."""
    try:
        return model_service.predict(request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Inference error: {exc}") from exc


@router.post("/predict/batch", dependencies=[Depends(verify_ml_service_key)])
def predict_batch(request: BatchPredictionRequest) -> dict[str, object]:
    """Run credit-risk inference for a validated batch of applicants."""
    results = []
    for item in request.items:
        try:
            results.append(model_service.predict(item))
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return {"success": True, "count": len(results), "predictions": results}


@router.get("/monitoring/metrics", dependencies=[Depends(verify_ml_service_key)])
def get_monitoring_metrics() -> dict[str, object]:
    """Return real-time ML inference latency, volume, coverage, and explanation metrics."""
    return {
        "success": True,
        "metrics": monitoring_tracker.get_summary(
            model_name=model_service.metadata.get("model_name"),
            model_version=model_service.metadata.get("model_version"),
        ),
    }
