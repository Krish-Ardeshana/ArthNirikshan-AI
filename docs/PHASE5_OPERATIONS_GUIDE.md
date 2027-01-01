# ArthNirikshan AI — Phase 5 Operations Guide

1. **Readiness Check:** `GET /api/health/ready` verifies both MongoDB Atlas connectivity and FastAPI ML model readiness.
2. **Monitoring Review:** Check `/model-monitoring` or `GET /api/monitoring/summary` for latency, error rate, and feature coverage.
3. **Fairness & Reliability:** Review `/responsible-ai` and `reports/phase5/` before any model promotion.
