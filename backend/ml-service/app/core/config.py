"""Environment-driven configuration for the ArthNirikshan AI ML Service."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

SERVICE_ROOT = Path(__file__).resolve().parent.parent.parent
REPO_ROOT = SERVICE_ROOT.parent.parent

load_dotenv(SERVICE_ROOT / ".env")


def _resolve_path(env_key: str, default_rel: str) -> Path:
    raw = os.getenv(env_key)
    if raw:
        p = Path(raw)
        return p if p.is_absolute() else (SERVICE_ROOT / p).resolve()
    return (REPO_ROOT / default_rel).resolve()


class Settings:
    """ML Service runtime configuration."""

    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8000"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    NODE_API_URL: str = os.getenv("NODE_API_URL", "http://127.0.0.1:5000")
    ML_SERVICE_SECRET: str = os.getenv("ML_SERVICE_SECRET", "")

    ML_MODEL_PATH: Path = _resolve_path("ML_MODEL_PATH", "ml-project/models/best_model/best_model.joblib")
    MODEL_METADATA_PATH: Path = _resolve_path("MODEL_METADATA_PATH", "ml-project/models/best_model/model_metadata.json")
    FEATURE_NAMES_PATH: Path = _resolve_path("FEATURE_NAMES_PATH", "ml-project/models/best_model/feature_names.json")
    THRESHOLD_CONFIG_PATH: Path = _resolve_path("THRESHOLD_CONFIG_PATH", "ml-project/models/best_model/threshold_config.json")
    FEATURE_DICTIONARY_PATH: Path = _resolve_path("FEATURE_DICTIONARY_PATH", "ml-project/reports/feature_dictionary.csv")
    SRC_ROOT_PATH: Path = _resolve_path("SRC_ROOT_PATH", "ml-project/src")

    # Configurable risk category thresholds (model-generated indicators, not lending decisions)
    RISK_LOW_MAX: float = float(os.getenv("RISK_LOW_MAX", "0.25"))
    RISK_MODERATE_MAX: float = float(os.getenv("RISK_MODERATE_MAX", "0.50"))
    RISK_ELEVATED_MAX: float = float(os.getenv("RISK_ELEVATED_MAX", "0.70"))

    def validate(self) -> None:
        if self.ENVIRONMENT == "production" and not self.ML_SERVICE_SECRET:
            raise RuntimeError("ML_SERVICE_SECRET must be configured in production.")


settings = Settings()
