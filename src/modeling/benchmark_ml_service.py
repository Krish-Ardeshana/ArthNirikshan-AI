"""Synthetic performance benchmark for the ArthNirikshan AI FastAPI ML Service."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import numpy as np
import psutil
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ML_SERVICE_ROOT = REPO_ROOT / "apps" / "ml-service"
if str(ML_SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(ML_SERVICE_ROOT))

os.environ["ML_SERVICE_SECRET"] = "benchmark-secret"
from app.core.config import settings
settings.ML_SERVICE_SECRET = "benchmark-secret"
from app.main import app


def run_benchmark(n_requests: int = 30) -> None:
    headers = {"X-ML-Service-Key": "benchmark-secret"}
    payload = {
        "assessment_reference": "ASM-BENCH-001",
        "applicant_form": {
            "age_years": 35,
            "code_gender": "F",
            "name_education_type": "Higher education",
            "is_employed": True,
            "employment_years": 6.0,
            "name_income_type": "Working",
            "amt_income_total": 180000.0,
            "name_contract_type": "Cash loans",
            "amt_credit": 400000.0,
            "amt_annuity": 22000.0,
            "ext_source_2": 0.62,
            "ext_source_3": 0.55,
            "name_family_status": "Married",
            "cnt_children": 1,
            "cnt_fam_members": 3,
            "flag_own_car": "N",
            "flag_own_realty": "Y",
            "name_housing_type": "House / apartment",
        },
    }

    proc = psutil.Process()
    latencies_ms: list[float] = []
    errors = 0

    t_startup0 = time.perf_counter()
    with TestClient(app) as client:
        startup_ms = (time.perf_counter() - t_startup0) * 1000.0
        t_total0 = time.perf_counter()
        for i in range(n_requests):
            payload["assessment_reference"] = f"ASM-BENCH-{i:03d}"
            t0 = time.perf_counter()
            res = client.post("/predict", json=payload, headers=headers)
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            if res.status_code != 200:
                errors += 1
        total_sec = time.perf_counter() - t_total0

    rss_mb = proc.memory_info().rss / (1024 ** 2)
    avg_ms = float(np.mean(latencies_ms))
    p50_ms = float(np.percentile(latencies_ms, 50))
    p95_ms = float(np.percentile(latencies_ms, 95))
    p99_ms = float(np.percentile(latencies_ms, 99))
    throughput = n_requests / max(total_sec, 1e-6)

    out_path = REPO_ROOT / "reports" / "phase5" / "performance_report.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# ArthNirikshan AI — Phase 5 Performance Benchmark Report",
        "",
        f"- **Synthetic Requests Executed:** {n_requests}",
        f"- **ML Service Startup Time:** {startup_ms:.2f} ms",
        f"- **Average Prediction + SHAP Latency:** {avg_ms:.2f} ms",
        f"- **p50 Latency:** {p50_ms:.2f} ms",
        f"- **p95 Latency:** {p95_ms:.2f} ms",
        f"- **p99 Latency:** {p99_ms:.2f} ms",
        f"- **Throughput:** {throughput:.2f} req/sec",
        f"- **Error Rate:** {errors / n_requests * 100:.2f}% ({errors} errors)",
        f"- **Process RSS Memory:** {rss_mb:.2f} MB",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Benchmark complete: avg={avg_ms:.2f}ms, p95={p95_ms:.2f}ms, RSS={rss_mb:.2f}MB")


if __name__ == "__main__":
    run_benchmark()
