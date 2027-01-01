import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

export function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/");
  };

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link to="/" className="brand">
          <span className="brand-badge">AN</span>
          <span>ArthNirikshan AI</span>
        </Link>

        <nav className="nav-links">
          {user ? (
            <>
              <NavLink to="/dashboard" className="nav-link">
                Dashboard
              </NavLink>
              <NavLink to="/assessments/new" className="nav-link">
                New Assessment
              </NavLink>
              <NavLink to="/history" className="nav-link">
                History
              </NavLink>
              <NavLink to="/analytics" className="nav-link">
                Analytics
              </NavLink>
              <NavLink to="/model-monitoring" className="nav-link">
                Monitoring
              </NavLink>
              <NavLink to="/responsible-ai" className="nav-link">
                Responsible AI
              </NavLink>
              <NavLink to="/settings" className="nav-link">
                Settings
              </NavLink>
              <button type="button" onClick={handleLogout} className="btn btn-secondary">
                Sign Out
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className="nav-link">
                Sign In
              </NavLink>
              <Link to="/register" className="btn btn-primary">
                Get Started
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
