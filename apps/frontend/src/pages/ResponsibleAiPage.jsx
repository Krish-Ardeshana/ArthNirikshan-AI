import { useEffect, useState } from "react";
import { responsibleAiApi } from "../services/api.js";

export function ResponsibleAiPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    responsibleAiApi
      .summary()
      .then((res) => setData(res))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="card">Loading Responsible AI audit...</div>;
  if (error) return <div className="alert-error">{error}</div>;

  const fairness = data?.fairness;
  const coverage = data?.featureCoverageAudit;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
      <div>
        <h1>Responsible AI & Fairness Audit</h1>
        <p className="form-hint">
          Holdout validation audit across demographic/socioeconomic groups and feature-coverage reliability analysis
        </p>
      </div>

      {coverage && (
        <div className="card">
          <h3 style={{ marginBottom: 12 }}>Feature Coverage & Prediction Reliability Audit</h3>
          <p className="form-hint" style={{ marginBottom: 12 }}>
            Comparison on {fairness?.validation_samples?.toLocaleString() || "61,503"} holdout validation applicants:
            Full 220 features vs Applicant-Form-Only ({coverage.applicant_form_features_count} features).
          </p>
          <table className="table">
            <thead>
              <tr>
                <th>Evaluation Mode</th>
                <th>PR-AUC</th>
                <th>ROC-AUC</th>
                <th>Brier Score</th>
                <th>Mean Pred Prob</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Full 220 Features</td>
                <td>{coverage.full_feature_metrics.pr_auc.toFixed(4)}</td>
                <td>{coverage.full_feature_metrics.roc_auc.toFixed(4)}</td>
                <td>{coverage.full_feature_metrics.brier_score.toFixed(4)}</td>
                <td>{coverage.full_feature_metrics.mean_predicted_prob.toFixed(4)}</td>
              </tr>
              <tr>
                <td>Applicant Form Only ({coverage.applicant_form_features_count} features)</td>
                <td>{coverage.applicant_form_metrics.pr_auc.toFixed(4)}</td>
                <td>{coverage.applicant_form_metrics.roc_auc.toFixed(4)}</td>
                <td>{coverage.applicant_form_metrics.brier_score.toFixed(4)}</td>
                <td>{coverage.applicant_form_metrics.mean_predicted_prob.toFixed(4)}</td>
              </tr>
            </tbody>
          </table>
          <div className="disclaimer-box" style={{ marginTop: 12 }}>{coverage.recommendation}</div>
        </div>
      )}

      {fairness && (
        <div className="card">
          <h3 style={{ marginBottom: 12 }}>Attribute-Level Fairness Indicators (Threshold = {fairness.decision_threshold})</h3>
          <table className="table">
            <thead>
              <tr>
                <th>Attribute</th>
                <th>Groups</th>
                <th>Demographic Parity Diff</th>
                <th>Equal Opportunity Diff</th>
                <th>Equalized Odds Diff</th>
                <th>Max Calibration Gap</th>
              </tr>
            </thead>
            <tbody>
              {fairness.attribute_summaries.map((s) => (
                <tr key={s.attribute}>
                  <td><strong>{s.attribute}</strong></td>
                  <td>{s.groups_evaluated}</td>
                  <td>{s.demographic_parity_diff?.toFixed(4)}</td>
                  <td>{s.equal_opportunity_diff?.toFixed(4)}</td>
                  <td>{s.equalized_odds_diff?.toFixed(4)}</td>
                  <td>{s.max_calibration_gap?.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="disclaimer-box">
        <strong>Responsible AI Notice:</strong> Fairness metrics are evaluated on historical Home Credit dataset
        labels and do not certify the model as unbiased. Protected attributes must never be used to automatically
        approve or reject real-world loans.
      </div>
    </div>
  );
}
