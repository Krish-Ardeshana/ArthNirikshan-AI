import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { ProbabilityGauge } from "../components/ProbabilityGauge.jsx";
import { RiskBadge } from "../components/RiskBadge.jsx";
import { AuthProvider } from "../context/AuthContext.jsx";
import { AnalyticsPage } from "../pages/AnalyticsPage.jsx";
import { AuthPage } from "../pages/AuthPage.jsx";
import { ModelMonitoringPage } from "../pages/ModelMonitoringPage.jsx";
import { NewAssessmentPage } from "../pages/NewAssessmentPage.jsx";
import { ResponsibleAiPage } from "../pages/ResponsibleAiPage.jsx";

describe("ArthNirikshan AI Frontend Components", () => {
  it("renders login form fields", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <AuthPage mode="login" />
        </MemoryRouter>
      </AuthProvider>
    );
    expect(screen.getByLabelText(/Email Address/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Password/i)).toBeInTheDocument();
  });

  it("renders registration form with name, email, and password", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <AuthPage mode="register" />
        </MemoryRouter>
      </AuthProvider>
    );
    expect(screen.getByLabelText(/Full Name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Email Address/i)).toBeInTheDocument();
  });

  it("renders 7-section New Assessment form", () => {
    render(
      <MemoryRouter>
        <NewAssessmentPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/1\. Personal Information/i)).toBeInTheDocument();
    expect(screen.getByText(/7\. Property & Asset Information/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Submit Credit Risk Assessment/i })).toBeInTheDocument();
  });

  it("renders RiskBadge and ProbabilityGauge accurately", () => {
    render(
      <div>
        <RiskBadge category="Moderate Estimated Risk" />
        <ProbabilityGauge probability={0.3456} threshold={0.5} />
      </div>
    );
    expect(screen.getByText("Moderate Estimated Risk")).toBeInTheDocument();
    expect(screen.getByText("34.56%")).toBeInTheDocument();
  });

  it("renders Phase 5 Analytics, Monitoring, and Responsible AI views", () => {
    render(
      <MemoryRouter>
        <AnalyticsPage />
        <ModelMonitoringPage />
        <ResponsibleAiPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/Advanced Credit Risk Analytics/i)).toBeInTheDocument();
    expect(screen.getByText(/Loading model monitoring metrics/i)).toBeInTheDocument();
    expect(screen.getByText(/Loading Responsible AI audit/i)).toBeInTheDocument();
  });
});
