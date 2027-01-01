"""Thread-safe prediction, latency, coverage, and explanation metrics tracker."""

from __future__ import annotations

import threading
from collections import Counter, deque
from datetime import datetime, timezone
from typing import Any

import numpy as np


class MonitoringTracker:
    """Tracks operational ML inference metrics without storing raw personal financial data."""

    def __init__(self, max_history: int = 1000) -> None:
        self._lock = threading.Lock()
        self._max_history = max_history
        self._started_at = datetime.now(timezone.utc).isoformat()
        self._request_count = 0
        self._success_count = 0
        self._failure_count = 0
        self._explanation_available_count = 0
        self._latencies_ms: deque[float] = deque(maxlen=max_history)
        self._probabilities: deque[float] = deque(maxlen=max_history)
        self._coverage_ratios: deque[float] = deque(maxlen=max_history)
        self._risk_counts: Counter[str] = Counter()

    def record_success(
        self,
        latency_ms: float,
        probability: float,
        risk_category: str,
        coverage_ratio: float,
        explanation_available: bool,
    ) -> None:
        with self._lock:
            self._request_count += 1
            self._success_count += 1
            if explanation_available:
                self._explanation_available_count += 1
            self._latencies_ms.append(float(latency_ms))
            self._probabilities.append(float(probability))
            self._coverage_ratios.append(float(coverage_ratio))
            self._risk_counts[risk_category] += 1

    def record_failure(self, latency_ms: float) -> None:
        with self._lock:
            self._request_count += 1
            self._failure_count += 1
            self._latencies_ms.append(float(latency_ms))

    def get_summary(self, model_name: str | None = None, model_version: str | None = None) -> dict[str, Any]:
        with self._lock:
            lats = list(self._latencies_ms)
            probs = list(self._probabilities)
            covs = list(self._coverage_ratios)

            avg_lat = round(float(np.mean(lats)), 2) if lats else 0.0
            p50_lat = round(float(np.percentile(lats, 50)), 2) if lats else 0.0
            p95_lat = round(float(np.percentile(lats, 95)), 2) if lats else 0.0
            err_rate = round(self._failure_count / self._request_count, 4) if self._request_count > 0 else 0.0
            exp_rate = (
                round(self._explanation_available_count / self._success_count, 4)
                if self._success_count > 0
                else 0.0
            )
            avg_cov = round(float(np.mean(covs)), 4) if covs else 0.0
            avg_prob = round(float(np.mean(probs)), 4) if probs else 0.0

            return {
                "started_at_utc": self._started_at,
                "model_name": model_name,
                "model_version": model_version,
                "request_count": self._request_count,
                "successful_predictions": self._success_count,
                "failed_predictions": self._failure_count,
                "error_rate": err_rate,
                "average_latency_ms": avg_lat,
                "p50_latency_ms": p50_lat,
                "p95_latency_ms": p95_lat,
                "explanation_success_rate": exp_rate,
                "average_feature_coverage": avg_cov,
                "average_predicted_probability": avg_prob,
                "risk_distribution": dict(self._risk_counts),
            }


monitoring_tracker = MonitoringTracker()
