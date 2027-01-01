import { useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";
import { authApi } from "../services/api.js";

export function ProfileSettingsPage() {
  const { user, logout } = useAuth();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");
    try {
      const res = await authApi.changePassword({ currentPassword, newPassword });
      setMessage(res.message);
      setCurrentPassword("");
      setNewPassword("");
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div style={{ maxWidth: 740, margin: "0 auto", display: "flex", flexDirection: "column", gap: 20 }}>
      <h1>Profile & Account Settings</h1>

      <div className="card">
        <h3 style={{ marginBottom: 12 }}>Account Information</h3>
        <div className="grid-2">
          <div>
            <div className="form-hint">Full Name</div>
            <strong>{user?.name}</strong>
          </div>
          <div>
            <div className="form-hint">Email Address</div>
            <strong>{user?.email}</strong>
          </div>
          <div>
            <div className="form-hint">Role</div>
            <strong>{user?.role}</strong>
          </div>
          <div>
            <div className="form-hint">Status</div>
            <strong>{user?.isActive ? "Active" : "Inactive"}</strong>
          </div>
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginBottom: 12 }}>Change Password</h3>
        {error && <div className="alert-error">{error}</div>}
        {message && <div className="alert-info">{message}</div>}

        <form onSubmit={handlePasswordChange}>
          <div className="form-group">
            <label className="form-label" htmlFor="currPwd">Current Password</label>
            <input id="currPwd" type="password" className="form-input" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} required />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="newPwd">New Password (min 8 chars)</label>
            <input id="newPwd" type="password" minLength={8} className="form-input" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} required />
          </div>
          <button type="submit" className="btn btn-primary">Update Password</button>
        </form>
      </div>

      <div className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <h3>Session Management</h3>
          <p className="form-hint">Sign out of your current JWT-authenticated session.</p>
        </div>
        <button type="button" onClick={logout} className="btn btn-danger">Sign Out</button>
      </div>
    </div>
  );
}
