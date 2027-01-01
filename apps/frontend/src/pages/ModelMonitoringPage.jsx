import { useEffect, useState } from "react";
import { monitoringApi } from "../services/api.js";

export function ModelMonitoringPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    monitoringApi
      .summary()
      .then((res) => setData(res.monitoring))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="card">Loading model monitoring metrics...</div>;
  if (error) return <div className="alert-error">{error}</div>;

  const ml = data?.mlServiceMetrics;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
      <div>
        <h1>Model Performance & Drift Monitoring</h1>
        <p className="form-hint">Operational telemetry from the private FastAPI ML inference service and MongoDB</p>
      </div>

      <div className="grid-4">
        <div className="card">
          <div className="form-hint">Active Model</div>
          <div style={{ fontSize: "1.35rem", fontWeight: 700, fontFamily: "Outfit, sans-serif", marginTop: 4 }}>
            {ml ? `${ml.model_name} (${ml.model_version})` : "Unavailable"}
          </div>
        </div>
        <div className="card">
          <div className="form-hint">Inference Requests</div>
          <div style={{ fontSize: "1.7rem", fontWeight: 700, fontFamily: "Outfit, sans-serif", marginTop: 4 }}>
            {ml?.request_count ?? 0}
          </div>
        </div>
        <div className="card">
          <div className="form-hint">Latency (Avg / p95)</div>
          <div style={{ fontSize: "1.35rem", fontWeight: 700, fontFamily: "Outfit, sans-serif", marginTop: 4 }}>
            {ml ? `${ml.average_latency_ms} ms / ${ml.p95_latency_ms} ms` : "—"}
          </div>
        </div>
        <div className="card">
          <div className="form-hint">Drift Baseline Status</div>
          <div style={{ fontSize: "1.35rem", fontWeight: 700, fontFamily: "Outfit, sans-serif", marginTop: 4 }}>
            {data?.driftBaselineStatus || "Not Configured"}
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3 style={{ marginBottom: 12 }}>Operational Reliability</h3>
          <table className="table">
            <tbody>
              <tr><td>Successful Predictions</td><td><strong>{ml?.successful_predictions ?? 0}</strong></td></tr>
              <tr><td>Failed Predictions</td><td><strong>{ml?.failed_predictions ?? 0}</strong></td></tr>
              <tr><td>Error Rate</td><td><strong>{((ml?.error_rate ?? 0) * 100).toFixed(2)}%</strong></td></tr>
              <tr><td>SHAP Explanation Rate</td><td><strong>{((ml?.explanation_success_rate ?? 0) * 100).toFixed(1)}%</strong></td></tr>
              <tr><td>Avg Feature Coverage</td><td><strong>{((ml?.average_feature_coverage ?? 0) * 100).toFixed(1)}%</strong></td></tr>
              <tr><td>Persisted Monitoring Events</td><td><strong>{data?.persistedMonitoringEvents ?? 0}</strong></td></tr>
            </tbody>
          </table>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: 12 }}>Configured Drift Alert Thresholds</h3>
          {data?.driftThresholds ? (
            <table className="table">
              <tbody>
                <tr><td>PSI Warning Threshold</td><td><strong>{data.driftThresholds.psi_warning}</strong></td></tr>
                <tr><td>PSI Significant Drift Threshold</td><td><strong>{data.driftThresholds.psi_significant_drift}</strong></td></tr>
                <tr><td>KS Test Alpha</td><td><strong>{data.driftThresholds.ks_pvalue_alpha}</strong></td></tr>
              </tbody>
            </table>
          ) : (
            <p className="form-hint">Drift baseline thresholds unavailable.</p>
          )}
          <div className="disclaimer-box" style={{ marginTop: 14 }}>
            Input data drift and prediction drift do not automatically imply accuracy degradation; labeled repayment
            outcomes are required to verify real-world performance changes.
          </div>
        </div>
      </div>
    </div>
  );
}
