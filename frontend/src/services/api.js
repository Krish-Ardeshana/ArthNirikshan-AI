const rawBaseUrl = import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? "http://localhost:5000/api" : "");
if (!rawBaseUrl) {
  throw new Error("VITE_API_BASE_URL is not configured for production.");
}
const API_BASE_URL = rawBaseUrl.replace(/\/$/, "");

export function getStoredToken() {
  return localStorage.getItem("arthnirikshan_token");
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem("arthnirikshan_token", token);
  } else {
    localStorage.removeItem("arthnirikshan_token");
  }
}

async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.message || `Request failed with status ${response.status}`);
  }
  return payload;
}

export const authApi = {
  register: (body) => apiRequest("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body) => apiRequest("/auth/login", { method: "POST", body: JSON.stringify(body) }),
  logout: () => apiRequest("/auth/logout", { method: "POST" }),
  me: () => apiRequest("/auth/me"),
  forgotPassword: (body) => apiRequest("/auth/forgot-password", { method: "POST", body: JSON.stringify(body) }),
  resetPassword: (body) => apiRequest("/auth/reset-password", { method: "POST", body: JSON.stringify(body) }),
  changePassword: (body) => apiRequest("/auth/change-password", { method: "POST", body: JSON.stringify(body) }),
};

export const assessmentApi = {
  create: (body) => apiRequest("/assessments", { method: "POST", body: JSON.stringify(body) }),
  list: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")
    ).toString();
    return apiRequest(`/assessments${qs ? `?${qs}` : ""}`);
  },
  getById: (id) => apiRequest(`/assessments/${id}`),
  remove: (id) => apiRequest(`/assessments/${id}`, { method: "DELETE" }),
  dashboardSummary: () => apiRequest("/dashboard/summary"),
};

function toQuery(params = {}) {
  const qs = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")
  ).toString();
  return qs ? `?${qs}` : "";
}

export const analyticsApi = {
  overview: (params) => apiRequest(`/analytics/overview${toQuery(params)}`),
  riskDistribution: (params) => apiRequest(`/analytics/risk-distribution${toQuery(params)}`),
  trends: (params) => apiRequest(`/analytics/assessment-trends${toQuery(params)}`),
  featureInsights: (params) => apiRequest(`/analytics/feature-insights${toQuery(params)}`),
  modelPerformance: () => apiRequest("/analytics/model-performance"),
  exportCsv: async (params) => {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE_URL}/analytics/export${toQuery(params)}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error("Failed to export CSV");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "arthnirikshan_assessments.csv";
    a.click();
    URL.revokeObjectURL(url);
  },
};

export const monitoringApi = {
  summary: () => apiRequest("/monitoring/summary"),
};

export const responsibleAiApi = {
  summary: () => apiRequest("/responsible-ai/fairness"),
};
