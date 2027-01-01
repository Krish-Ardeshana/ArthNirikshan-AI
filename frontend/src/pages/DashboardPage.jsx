import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { RiskBadge } from "../components/RiskBadge.jsx";
import { assessmentApi } from "../services/api.js";

export function DashboardPage() {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    assessmentApi
      .dashboardSummary()
      .then((res) => setSummary(res.summary))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="card">Loading dashboard metrics...</div>;
  if (error) return <div className="alert-error">{error}</div>;

  const total = summary?.totalAssessments || 0;
  const avgPct = ((summary?.averageProbability || 0) * 100).toFixed(2);
  const distribution = summary?.riskDistribution || [];
  const recent = summary?.recentAssessments || [];
  const modelInfo = summary?.modelInfo;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1>Credit Risk Dashboard</h1>
          <p className="form-hint">Real-time summary of your authorized applicant assessments</p>
        </div>
        <Link to="/assessments/new" className="btn btn-primary">
          + New Credit Assessment
        </Link>
      </div>

      <div className="grid-3">
        <div className="card">
          <div className="form-hint">Total Assessments</div>
          <div style={{ fontSize: "2rem", fontWeight: 700, fontFamily: "Outfit, sans-serif", marginTop: 6 }}>
            {total}
          </div>
        </div>
        <div className="card">
          <div className="form-hint">Average Predicted Risk</div>
          <div style={{ fontSize: "2rem", fontWeight: 700, fontFamily: "Outfit, sans-serif", marginTop: 6 }}>
            {avgPct}%
          </div>
        </div>
        <div className="card">
          <div className="form-hint">Active ML Model</div>
          <div style={{ fontSize: "1.25rem", fontWeight: 700, fontFamily: "Outfit, sans-serif", marginTop: 6 }}>
            {modelInfo ? `${modelInfo.model_name} (${modelInfo.model_version})` : "ML Service Offline"}
          </div>
          {modelInfo?.validation_metrics?.pr_auc && (
            <div className="form-hint">
              Validation PR-AUC: {Number(modelInfo.validation_metrics.pr_auc).toFixed(4)} | ROC-AUC:{" "}
              {Number(modelInfo.validation_metrics.roc_auc).toFixed(4)}
            </div>
          )}
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3 style={{ marginBottom: 14 }}>Risk Category Distribution</h3>
          {distribution.length === 0 ? (
            <p className="form-hint">No assessments submitted yet.</p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {distribution.map((d) => {
                const widthPct = total > 0 ? Math.round((d.count / total) * 100) : 0;
                return (
                  <div key={d.category}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.86rem", marginBottom: 4 }}>
                      <span>{d.category}</span>
                      <strong>{d.count} ({widthPct}%)</strong>
                    </div>
                    <div style={{ height: 10, background: "var(--bg-subtle)", borderRadius: 999 }}>
                      <div style={{ width: `${widthPct}%`, height: "100%", background: "var(--accent-green)", borderRadius: 999 }} />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="card">
          <h3 style={{ marginBottom: 14 }}>Recent Assessments</h3>
          {recent.length === 0 ? (
            <p className="form-hint">Submit your first applicant assessment to see results here.</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Probability</th>
                  <th>Risk Category</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((item) => (
                  <tr key={item._id}>
                    <td>
                      <Link to={`/assessments/${item._id}`}>{item.assessmentReference}</Link>
                    </td>
                    <td>{(item.predictionProbability * 100).toFixed(2)}%</td>
                    <td>
                      <RiskBadge category={item.riskCategory} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
