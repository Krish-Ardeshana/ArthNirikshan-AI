import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ProbabilityGauge } from "../components/ProbabilityGauge.jsx";
import { RiskBadge } from "../components/RiskBadge.jsx";
import { assessmentApi } from "../services/api.js";

export function AssessmentResultPage() {
  const { id } = useParams();
  const location = useLocation();
  const [assessment, setAssessment] = useState(location.state?.assessment || null);
  const [loading, setLoading] = useState(!location.state?.assessment);
  const [error, setError] = useState("");

  useEffect(() => {
    if (assessment && assessment._id === id) return;
    setLoading(true);
    assessmentApi
      .getById(id)
      .then((res) => setAssessment(res.assessment))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [id, assessment]);

  if (loading) return <div className="card">Loading assessment report...</div>;
  if (error) return <div className="alert-error">{error}</div>;
  if (!assessment) return <div className="alert-error">Assessment not found.</div>;

  const explanations = assessment.predictionExplanation || [];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <span className="form-hint">Assessment Reference</span>
          <h1>{assessment.assessmentReference}</h1>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <Link to="/history" className="btn btn-secondary">Back to History</Link>
          <Link to="/assessments/new" className="btn btn-primary">New Assessment</Link>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
            <h3>Estimated Payment-Difficulty Probability</h3>
            <RiskBadge category={assessment.riskCategory} />
          </div>
          <ProbabilityGauge probability={assessment.predictionProbability} threshold={assessment.decisionThreshold} />
          <div style={{ marginTop: 16, fontSize: "0.86rem", color: "var(--text-muted)" }}>
            Model: <strong>{assessment.modelName}</strong> ({assessment.modelVersion}) | Assessed:{" "}
            {new Date(assessment.createdAt).toLocaleString()}
          </div>
        </div>

        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <h3>Model Feature Contract & Coverage</h3>
            <span className="badge badge-moderate">
              {assessment.featureCoverage?.coverage_category || "Limited Feature Coverage"}
            </span>
          </div>
          <p className="form-hint" style={{ fontSize: "0.9rem", marginBottom: 10 }}>
            Mode: <strong>{assessment.featureCoverage?.mode || "applicant_form"}</strong> —{" "}
            {assessment.featureCoverage?.provided_features_count || 0} of{" "}
            {assessment.featureCoverage?.total_model_features || 220} model features supplied directly (
            {((assessment.featureCoverage?.coverage_ratio || 0) * 100).toFixed(1)}%).
          </p>
          {assessment.featureCoverage?.reliability_warning && (
            <div className="alert-error" style={{ marginBottom: 10 }}>
              {assessment.featureCoverage.reliability_warning}
            </div>
          )}
          <div className="disclaimer-box">{assessment.disclaimer}</div>
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginBottom: 12 }}>Top Contributing Factors (SHAP Explanations)</h3>
        {assessment.explanationStatus !== "available" || explanations.length === 0 ? (
          <p className="form-hint">
            Individual SHAP explanation is currently unavailable for this assessment. No synthetic explanation was generated.
          </p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Feature Description</th>
                <th>Direction</th>
                <th>SHAP Contribution</th>
              </tr>
            </thead>
            <tbody>
              {explanations.map((item) => {
                const isRiskUp = item.direction === "increases_risk";
                return (
                  <tr key={item.feature_name}>
                    <td>
                      <strong>{item.description}</strong>
                      <div className="form-hint">{item.feature_name}</div>
                    </td>
                    <td>
                      <span className={`badge ${isRiskUp ? "badge-high" : "badge-low"}`}>
                        {isRiskUp ? "Increases Estimated Risk" : "Decreases Estimated Risk"}
                      </span>
                    </td>
                    <td style={{ fontFamily: "monospace", fontWeight: 600 }}>
                      {item.contribution > 0 ? `+${item.contribution.toFixed(4)}` : item.contribution.toFixed(4)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      <div className="card">
        <h3 style={{ marginBottom: 12 }}>Submitted Applicant Inputs</h3>
        <div className="grid-4">
          {Object.entries(assessment.inputFeatures || {}).map(([k, v]) => (
            <div key={k} style={{ padding: "8px 10px", background: "var(--bg-subtle)", borderRadius: "var(--radius-sm)" }}>
              <div className="form-hint">{k}</div>
              <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>{v === null || v === "" ? "—" : String(v)}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
