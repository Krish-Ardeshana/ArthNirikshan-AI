import { Link } from "react-router-dom";
import { Navbar } from "../components/Navbar.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export function LandingPage() {
  const { user } = useAuth();

  return (
    <div>
      <Navbar />
      <section className="container" style={{ padding: "56px 24px 40px" }}>
        <div style={{ maxWidth: 740 }}>
          <span className="badge badge-low" style={{ marginBottom: 14 }}>
            Credit Risk & Explainable AI Platform
          </span>
          <h1 style={{ fontSize: "2.6rem", lineHeight: 1.15, marginBottom: 16 }}>
            Smarter Lending. Deeper Financial Insights.
          </h1>
          <p style={{ fontSize: "1.08rem", color: "var(--text-muted)", marginBottom: 28 }}>
            ArthNirikshan AI evaluates applicant credit-risk profiles using a validated LightGBM model trained on
            historical lending data, delivering probability estimates paired with transparent SHAP feature explanations.
          </p>
          <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
            <Link to={user ? "/dashboard" : "/register"} className="btn btn-primary">
              {user ? "Open Dashboard" : "Create Analyst Account"}
            </Link>
            <Link to={user ? "/assessments/new" : "/login"} className="btn btn-secondary">
              {user ? "New Credit Assessment" : "Sign In"}
            </Link>
          </div>
        </div>
      </section>

      <section className="container" style={{ padding: "24px 24px 40px" }}>
        <h2 style={{ marginBottom: 18 }}>How the Platform Works</h2>
        <div className="grid-3">
          <div className="card">
            <h3>1. Structured Intake</h3>
            <p className="form-hint" style={{ fontSize: "0.92rem", marginTop: 8 }}>
              Capture applicant personal, employment, income, loan, household, and asset attributes with strict
              client-side and server-side validation.
            </p>
          </div>
          <div className="card">
            <h3>2. ML Risk Scoring</h3>
            <p className="form-hint" style={{ fontSize: "0.92rem", marginTop: 8 }}>
              Our private FastAPI inference service applies the Phase 3 preprocessing pipeline and LightGBM model to
              estimate payment-difficulty probability.
            </p>
          </div>
          <div className="card">
            <h3>3. SHAP Explainability</h3>
            <p className="form-hint" style={{ fontSize: "0.92rem", marginTop: 8 }}>
              Review top positive and negative feature contributions alongside clear risk categories and audit-ready
              assessment records.
            </p>
          </div>
        </div>
      </section>

      <section className="container" style={{ padding: "16px 24px 48px" }}>
        <div className="grid-2">
          <div className="card">
            <h3>Credit Risk Intelligence</h3>
            <p className="form-hint" style={{ fontSize: "0.92rem", marginTop: 8 }}>
              Risk categories (Lower, Moderate, Elevated, Higher Estimated Risk) serve as decision-support indicators
              for underwriters and never replace human credit judgment.
            </p>
          </div>
          <div className="card">
            <h3>Security & Data Privacy</h3>
            <p className="form-hint" style={{ fontSize: "0.92rem", marginTop: 8 }}>
              Protected by bcrypt password hashing, JWT authentication, per-user ownership isolation, rate limiting,
              and private ML service authentication.
            </p>
          </div>
        </div>
      </section>

      <footer style={{ borderTop: "1px solid var(--border-neutral)", padding: "24px 0", background: "var(--bg-surface)" }}>
        <div className="container" style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
          <span className="form-hint">ArthNirikshan AI — Credit Risk Intelligence Platform</span>
          <span className="form-hint">Model-generated estimates are statistical indicators, not automated loan decisions.</span>
        </div>
      </footer>
    </div>
  );
}
