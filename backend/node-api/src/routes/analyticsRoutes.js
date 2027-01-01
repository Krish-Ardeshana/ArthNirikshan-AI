import { Router } from "express";
import {
  exportAssessmentsCsv,
  getAnalyticsOverview,
  getAssessmentTrends,
  getFeatureInsights,
  getModelPerformance,
  getMonitoringSummary,
  getResponsibleAiSummary,
  getRiskDistribution,
} from "../controllers/analyticsController.js";
import { requireAuth } from "../middleware/authMiddleware.js";

const router = Router();
router.use(requireAuth);

router.get("/analytics/overview", getAnalyticsOverview);
router.get("/analytics/risk-distribution", getRiskDistribution);
router.get("/analytics/assessment-trends", getAssessmentTrends);
router.get("/analytics/feature-insights", getFeatureInsights);
router.get("/analytics/model-performance", getModelPerformance);
router.get("/analytics/export", exportAssessmentsCsv);

router.get("/monitoring/summary", getMonitoringSummary);
router.get("/responsible-ai/fairness", getResponsibleAiSummary);

export default router;
