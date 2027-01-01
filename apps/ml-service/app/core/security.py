"""Private service authentication for FastAPI ML Service."""

from __future__ import annotations

import hmac

from fastapi import Header, HTTPException, status

from app.core.config import settings


def verify_ml_service_key(x_ml_service_key: str | None = Header(default=None)) -> None:
    """Validate internal shared secret header between Node.js backend and FastAPI ML service."""
    configured = settings.ML_SERVICE_SECRET
    if not configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ML service authentication secret is not configured.",
        )
    if not x_ml_service_key or not hmac.compare_digest(x_ml_service_key, configured):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing ML service authentication key.",
        )
