# ArthNirikshan AI — Phase 6 Performance Benchmark Report

Measured locally on the FastAPI ML Service (`apps/ml-service`) using 30 synthetic requests (including full LightGBM inference + SHAP explanation):
- **Startup Time:** `746.65 ms`
- **Average Latency:** `79.51 ms`
- **p50 Latency:** `79.10 ms`
- **p95 Latency:** `91.14 ms`
- **p99 Latency:** `102.70 ms`
- **Throughput:** `12.58 req/sec`
- **Error Rate:** `0.00%`
- **Process RSS Memory:** `257.00 MB`
- **Frontend Production Bundle (`vite build`):** Built cleanly into route-based code-split chunks (`dist/`).

*Live VPS end-to-end latency should be re-measured after cloud provisioning.*
