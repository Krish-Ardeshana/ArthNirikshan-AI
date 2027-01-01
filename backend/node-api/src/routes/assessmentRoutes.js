import { Router } from "express";
import {
  createAssessment,
  deleteAssessment,
  getAssessmentById,
  getDashboardSummary,
  listAssessments,
} from "../controllers/assessmentController.js";
import { requireAuth } from "../middleware/authMiddleware.js";

const router = Router();

router.use(requireAuth);

router.post("/assessments", createAssessment);
router.get("/assessments", listAssessments);
router.get("/assessments/:id", getAssessmentById);
router.delete("/assessments/:id", deleteAssessment);
router.get("/dashboard/summary", getDashboardSummary);

export default router;
