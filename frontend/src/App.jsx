import { lazy, Suspense } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext.jsx";
import { ProtectedRoute } from "./layouts/AppLayout.jsx";
import { AuthPage } from "./pages/AuthPage.jsx";
import { LandingPage } from "./pages/LandingPage.jsx";

const DashboardPage = lazy(() => import("./pages/DashboardPage.jsx").then((m) => ({ default: m.DashboardPage })));
const NewAssessmentPage = lazy(() => import("./pages/NewAssessmentPage.jsx").then((m) => ({ default: m.NewAssessmentPage })));
const AssessmentResultPage = lazy(() => import("./pages/AssessmentResultPage.jsx").then((m) => ({ default: m.AssessmentResultPage })));
const HistoryPage = lazy(() => import("./pages/HistoryPage.jsx").then((m) => ({ default: m.HistoryPage })));
const ProfileSettingsPage = lazy(() => import("./pages/ProfileSettingsPage.jsx").then((m) => ({ default: m.ProfileSettingsPage })));
const AnalyticsPage = lazy(() => import("./pages/AnalyticsPage.jsx").then((m) => ({ default: m.AnalyticsPage })));
const ModelMonitoringPage = lazy(() => import("./pages/ModelMonitoringPage.jsx").then((m) => ({ default: m.ModelMonitoringPage })));
const ResponsibleAiPage = lazy(() => import("./pages/ResponsibleAiPage.jsx").then((m) => ({ default: m.ResponsibleAiPage })));

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Suspense fallback={<div className="container page-shell"><div className="card">Loading view...</div></div>}>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<AuthPage mode="login" />} />
            <Route path="/register" element={<AuthPage mode="register" />} />
            <Route path="/forgot-password" element={<AuthPage mode="forgot" />} />
            <Route path="/reset-password" element={<AuthPage mode="reset" />} />

            <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
            <Route path="/assessments/new" element={<ProtectedRoute><NewAssessmentPage /></ProtectedRoute>} />
            <Route path="/assessments/:id" element={<ProtectedRoute><AssessmentResultPage /></ProtectedRoute>} />
            <Route path="/history" element={<ProtectedRoute><HistoryPage /></ProtectedRoute>} />
            <Route path="/analytics" element={<ProtectedRoute><AnalyticsPage /></ProtectedRoute>} />
            <Route path="/model-monitoring" element={<ProtectedRoute><ModelMonitoringPage /></ProtectedRoute>} />
            <Route path="/responsible-ai" element={<ProtectedRoute><ResponsibleAiPage /></ProtectedRoute>} />
            <Route path="/settings" element={<ProtectedRoute><ProfileSettingsPage /></ProtectedRoute>} />
          </Routes>
        </Suspense>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
