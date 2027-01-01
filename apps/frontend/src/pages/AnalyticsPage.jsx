import { useEffect, useState } from "react";
import { analyticsApi } from "../services/api.js";

export function AnalyticsPage() {
  const [overview, setOverview] = useState(null);
  const [distribution, setDistribution] = useState([]);
  const [trends, setTrends] = useState([]);
  const [insights, setInsights] = useState([]);
  const [granularity, setGranularity] = useState("daily");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const params = { startDate, endDate };
      const [ov, dist, tr, feat] = await Promise.all([
        analyticsApi.overview(params),
        analyticsApi.riskDistribution(params),
        analyticsApi.trends({ ...params, granularity }),
        analyticsApi.featureInsights(params),
      ]);
      setOverview(ov.overview);
      setDistribution(dist.distribution || []);
      setTrends(tr.trends || []);
      setInsights(feat.insights || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [granularity]);

  const handleExport = async () => {
    try {
      await analyticsApi.exportCsv({ startDate, endDate });
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1>Advanced Credit Risk Analytics</h1>
          <p className="form-hint">Aggregated insights from your authorized assessment records</p>
        </div>
        <button type="button" onClick={handleExport} className="btn btn-primary">
          Export Authorized CSV
        </button>
      </div>

      <div className="card">
        <div className="grid-4" style={{ alignItems: "end" }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="granularity">Trend Granularity</label>
            <select id="granularity" className="form-select" value={granularity} onChange={(e) => setGranularity(e.target.value)}>
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="anStart">Start Date</label>
            <input id="anStart" type="date" className="form-input" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="anEnd">End Date</label>
            <input id="anEnd" type="date" className="form-input" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
          </div>
          <button type="button" className="btn btn-secondary" onClick={loadData}>Apply Filters</button>
        </div>
      </div>

      {error && <div className="alert-error">{error}</div>}
      {loading ? (
        <div className="card">Loading analytics...</div>
      ) : (
        <>
          <div className="grid-3">
            <div className="card">
              <div className="form-hint">Total Assessments</div>
              <div style={{ fontSize: "2rem", fontWeight: 700, fontFamily: "Outfit, sans-serif" }}>
                {overview?.totalAssessments ?? 0}
              </div>
            </div>
            <div className="card">
              <div className="form-hint">Mean Predicted Probability</div>
              <div style={{ fontSize: "2rem", fontWeight: 700, fontFamily: "Outfit, sans-serif" }}>
                {((overview?.averagePredictedProbability ?? 0) * 100).toFixed(2)}%
              </div>
            </div>
            <div className="card">
              <div className="form-hint">Median Predicted Probability</div>
              <div style={{ fontSize: "2rem", fontWeight: 700, fontFamily: "Outfit, sans-serif" }}>
                {((overview?.medianPredictedProbability ?? 0) * 100).toFixed(2)}%
              </div>
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <h3 style={{ marginBottom: 14 }}>Risk Category Distribution</h3>
              {distribution.length === 0 ? (
                <p className="form-hint">No assessments in selected range.</p>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  {distribution.map((d) => (
                    <div key={d.category}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.86rem", marginBottom: 4 }}>
                        <span>{d.category}</span>
                        <strong>{d.count} ({d.percentage}%)</strong>
                      </div>
                      <div style={{ height: 10, background: "var(--bg-subtle)", borderRadius: 999 }}>
                        <div style={{ width: `${d.percentage}%`, height: "100%", background: "var(--accent-green)", borderRadius: 999 }} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="card">
              <h3 style={{ marginBottom: 14 }}>Assessment Volume & Probability Trends</h3>
              {trends.length === 0 ? (
                <p className="form-hint">No trend records in selected range.</p>
              ) : (
                <table className="table">
                  <thead>
                    <tr>
                      <th>Period</th>
                      <th>Assessments</th>
                      <th>Avg Pred Prob</th>
                    </tr>
                  </thead>
                  <tbody>
                    {trends.map((t) => (
                      <tr key={t.period}>
                        <td>{t.period}</td>
                        <td>{t.count}</td>
                        <td>{(t.avgProbability * 100).toFixed(2)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>

          <div className="card">
            <h3 style={{ marginBottom: 12 }}>Frequently Contributing SHAP Features (Non-Causal)</h3>
            {insights.length === 0 ? (
              <p className="form-hint">No SHAP explanations recorded yet.</p>
            ) : (
              <table className="table">
                <thead>
                  <tr>
                    <th>Feature</th>
                    <th>Description</th>
                    <th>Direction</th>
                    <th>Avg |SHAP|</th>
                    <th>Count</th>
                  </tr>
                </thead>
                <tbody>
                  {insights.map((item) => (
                    <tr key={item.feature_name}>
                      <td><code>{item.feature_name}</code></td>
                      <td>{item.description}</td>
                      <td>{item.direction === "increases_risk" ? "Increases Risk" : "Decreases Risk"}</td>
                      <td>{item.avg_abs_shap.toFixed(4)}</td>
                      <td>{item.explanations_count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </>
      )}
    </div>
  );
}
