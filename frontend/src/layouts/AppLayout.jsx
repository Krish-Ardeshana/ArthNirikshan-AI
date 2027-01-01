import { Navigate } from "react-router-dom";
import { Navbar } from "../components/Navbar.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export function AppLayout({ children }) {
  return (
    <div>
      <Navbar />
      <main className="container page-shell">{children}</main>
    </div>
  );
}

export function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="container page-shell">
        <div className="card">Loading session...</div>
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <AppLayout>{children}</AppLayout>;
}
