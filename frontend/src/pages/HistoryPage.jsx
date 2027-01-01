import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { RiskBadge } from "../components/RiskBadge.jsx";
import { assessmentApi } from "../services/api.js";

export function HistoryPage() {
  const [items, setItems] = useState([]);
  const [pagination, setPagination] = useState({ page: 1, totalPages: 1, total: 0 });
  const [search, setSearch] = useState("");
  const [riskCategory, setRiskCategory] = useState("");
  const [sortBy, setSortBy] = useState("createdAt");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchHistory = async (page = 1) => {
    setLoading(true);
    setError("");
    try {
      const res = await assessmentApi.list({
        page,
        limit: 10,
        search,
        riskCategory,
        sortBy,
        startDate,
        endDate,
      });
      setItems(res.items || []);
      setPagination(res.pagination || { page: 1, totalPages: 1, total: 0 });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory(1);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [riskCategory, sortBy]);

  const handleDelete = async (id) => {
    try {
      await assessmentApi.remove(id);
      fetchHistory(pagination.page);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h1>Assessment History</h1>
          <p className="form-hint">Search, filter, and review your saved credit-risk assessments</p>
        </div>
        <Link to="/assessments/new" className="btn btn-primary">+ New Assessment</Link>
      </div>

      <div className="card">
        <div className="grid-4" style={{ alignItems: "end" }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="search">Reference Search</label>
            <input id="search" className="form-input" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="ASM-..." />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="riskCategory">Risk Category</label>
            <select id="riskCategory" className="form-select" value={riskCategory} onChange={(e) => setRiskCategory(e.target.value)}>
              <option value="">All Categories</option>
              <option value="Lower Estimated Risk">Lower Estimated Risk</option>
              <option value="Moderate Estimated Risk">Moderate Estimated Risk</option>
              <option value="Elevated Estimated Risk">Elevated Estimated Risk</option>
              <option value="Higher Estimated Risk">Higher Estimated Risk</option>
            </select>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="sortBy">Sort By</label>
            <select id="sortBy" className="form-select" value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
              <option value="createdAt">Newest First</option>
              <option value="predictionProbability">Highest Risk Probability</option>
            </select>
          </div>
          <button type="button" className="btn btn-secondary" onClick={() => fetchHistory(1)}>
            Apply Filters
          </button>
        </div>
        <div className="grid-2" style={{ marginTop: 12 }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="startDate">From Date</label>
            <input id="startDate" type="date" className="form-input" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="endDate">To Date</label>
            <input id="endDate" type="date" className="form-input" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
          </div>
        </div>
      </div>

      {error && <div className="alert-error">{error}</div>}

      <div className="card">
        {loading ? (
          <p className="form-hint">Loading assessments...</p>
        ) : items.length === 0 ? (
          <p className="form-hint">No matching assessments found.</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Reference</th>
                <th>Date</th>
                <th>Probability</th>
                <th>Risk Category</th>
                <th>Model</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item._id}>
                  <td>
                    <Link to={`/assessments/${item._id}`}>{item.assessmentReference}</Link>
                  </td>
                  <td>{new Date(item.createdAt).toLocaleDateString()}</td>
                  <td>{(item.predictionProbability * 100).toFixed(2)}%</td>
                  <td><RiskBadge category={item.riskCategory} /></td>
                  <td>{item.modelName} ({item.modelVersion})</td>
                  <td style={{ display: "flex", gap: 8 }}>
                    <Link to={`/assessments/${item._id}`} className="btn btn-secondary" style={{ padding: "5px 10px", fontSize: "0.8rem" }}>
                      View
                    </Link>
                    <button type="button" onClick={() => handleDelete(item._id)} className="btn btn-danger" style={{ padding: "5px 10px", fontSize: "0.8rem" }}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 16 }}>
          <span className="form-hint">
            Page {pagination.page} of {pagination.totalPages} ({pagination.total} total)
          </span>
          <div style={{ display: "flex", gap: 8 }}>
            <button type="button" className="btn btn-secondary" disabled={pagination.page <= 1} onClick={() => fetchHistory(pagination.page - 1)}>
              Previous
            </button>
            <button type="button" className="btn btn-secondary" disabled={pagination.page >= pagination.totalPages} onClick={() => fetchHistory(pagination.page + 1)}>
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
