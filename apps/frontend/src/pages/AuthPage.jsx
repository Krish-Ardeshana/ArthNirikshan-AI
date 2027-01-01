import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Navbar } from "../components/Navbar.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { authApi } from "../services/api.js";

export function AuthPage({ mode = "login" }) {
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setInfo("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login({ email, password });
        navigate("/dashboard");
      } else if (mode === "register") {
        if (name.trim().length < 2) throw new Error("Name must be at least 2 characters.");
        if (password.length < 8) throw new Error("Password must be at least 8 characters.");
        await register({ name, email, password });
        navigate("/dashboard");
      } else if (mode === "forgot") {
        const res = await authApi.forgotPassword({ email });
        setInfo(
          res.devResetToken
            ? `${res.message} Dev reset token: ${res.devResetToken}`
            : res.message
        );
      } else if (mode === "reset") {
        const res = await authApi.resetPassword({ token: resetToken, newPassword: password });
        setInfo(res.message);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const titles = {
    login: "Sign In to ArthNirikshan AI",
    register: "Create Analyst Account",
    forgot: "Forgot Password",
    reset: "Reset Your Password",
  };

  return (
    <div>
      <Navbar />
      <div className="container page-shell" style={{ maxWidth: 460 }}>
        <div className="card">
          <h2 style={{ marginBottom: 6 }}>{titles[mode]}</h2>
          <p className="form-hint" style={{ marginBottom: 20 }}>
            Secure credit-risk assessment workspace
          </p>

          {error && <div className="alert-error">{error}</div>}
          {info && <div className="alert-info">{info}</div>}

          <form onSubmit={handleSubmit}>
            {mode === "register" && (
              <div className="form-group">
                <label className="form-label" htmlFor="name">Full Name</label>
                <input
                  id="name"
                  className="form-input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>
            )}

            {(mode === "login" || mode === "register" || mode === "forgot") && (
              <div className="form-group">
                <label className="form-label" htmlFor="email">Email Address</label>
                <input
                  id="email"
                  type="email"
                  className="form-input"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>
            )}

            {mode === "reset" && (
              <div className="form-group">
                <label className="form-label" htmlFor="resetToken">Reset Token</label>
                <input
                  id="resetToken"
                  className="form-input"
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  required
                />
              </div>
            )}

            {(mode === "login" || mode === "register" || mode === "reset") && (
              <div className="form-group">
                <label className="form-label" htmlFor="password">
                  {mode === "reset" ? "New Password" : "Password"}
                </label>
                <input
                  id="password"
                  type="password"
                  className="form-input"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  minLength={mode === "login" ? 1 : 8}
                  required
                />
              </div>
            )}

            <button type="submit" className="btn btn-primary" style={{ width: "100%", marginTop: 6 }} disabled={submitting}>
              {submitting ? "Please wait..." : titles[mode]}
            </button>
          </form>

          <div style={{ marginTop: 18, fontSize: "0.86rem", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
            {mode === "login" && (
              <>
                <Link to="/forgot-password">Forgot password?</Link>
                <Link to="/register">Need an account?</Link>
              </>
            )}
            {mode === "register" && <Link to="/login">Already have an account? Sign in</Link>}
            {mode === "forgot" && <Link to="/reset-password">Have a token? Reset password</Link>}
            {mode === "reset" && <Link to="/login">Back to Sign In</Link>}
          </div>
        </div>
      </div>
    </div>
  );
}
