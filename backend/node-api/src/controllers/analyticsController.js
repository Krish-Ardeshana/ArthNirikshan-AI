import fs from "fs/promises";
import path from "path";
import { fileURLToPath } from "url";
import { Assessment } from "../models/Assessment.js";
import { PredictionMonitoring } from "../models/PredictionMonitoring.js";
import { recordAuditLog } from "../services/auditService.js";
import { fetchMlModelInfo } from "../services/mlServiceClient.js";
import axios from "axios";
import { env } from "../config/env.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../../../../");

function csvEscape(val) {
  const str = String(val ?? "");
  // Prevent CSV formula injection
  const safe = /^[=+\-@]/.test(str) ? `'${str}` : str;
  return `"${safe.replace(/"/g, '""')}"`;
}

function buildDateFilter(req) {
  const filter = { userId: req.user._id };
  if (req.query.startDate || req.query.endDate) {
    filter.createdAt = {};
    if (req.query.startDate) filter.createdAt.$gte = new Date(req.query.startDate);
    if (req.query.endDate) filter.createdAt.$lte = new Date(req.query.endDate);
  }
  return filter;
}

export async function getAnalyticsOverview(req, res, next) {
  try {
    const filter = buildDateFilter(req);
    const docs = await Assessment.find(filter)
      .select("predictionProbability riskCategory modelVersion createdAt")
      .lean();

    const total = docs.length;
    const probs = docs.map((d) => d.predictionProbability).sort((a, b) => a - b);
    const avgProb = total > 0 ? probs.reduce((a, b) => a + b, 0) / total : 0;
    const medianProb =
      total === 0 ? 0 : total % 2 === 1 ? probs[(total - 1) / 2] : (probs[total / 2 - 1] + probs[total / 2]) / 2;

    const modelVersions = {};
    for (const d of docs) {
      modelVersions[d.modelVersion] = (modelVersions[d.modelVersion] || 0) + 1;
    }

    return res.json({
      success: true,
      overview: {
        totalAssessments: total,
        averagePredictedProbability: Number(avgProb.toFixed(4)),
        medianPredictedProbability: Number(medianProb.toFixed(4)),
        modelVersionDistribution: Object.entries(modelVersions).map(([version, count]) => ({ version, count })),
      },
    });
  } catch (err) {
    return next(err);
  }
}

export async function getRiskDistribution(req, res, next) {
  try {
    const filter = buildDateFilter(req);
    const agg = await Assessment.aggregate([
      { $match: filter },
      { $group: { _id: "$riskCategory", count: { $sum: 1 } } },
    ]);
    const total = agg.reduce((acc, row) => acc + row.count, 0);
    return res.json({
      success: true,
      distribution: agg.map((row) => ({
        category: row._id,
        count: row.count,
        percentage: total > 0 ? Number(((row.count / total) * 100).toFixed(2)) : 0,
      })),
    });
  } catch (err) {
    return next(err);
  }
}

export async function getAssessmentTrends(req, res, next) {
  try {
    const filter = buildDateFilter(req);
    const granularity = req.query.granularity === "monthly" ? "%Y-%m" : req.query.granularity === "weekly" ? "%Y-W%V" : "%Y-%m-%d";
    const trends = await Assessment.aggregate([
      { $match: filter },
      {
        $group: {
          _id: { $dateToString: { format: granularity, date: "$createdAt" } },
          count: { $sum: 1 },
          avgProbability: { $avg: "$predictionProbability" },
        },
      },
      { $sort: { _id: 1 } },
    ]);
    return res.json({
      success: true,
      granularity: req.query.granularity || "daily",
      trends: trends.map((t) => ({
        period: t._id,
        count: t.count,
        avgProbability: Number((t.avgProbability || 0).toFixed(4)),
      })),
    });
  } catch (err) {
    return next(err);
  }
}

export async function getFeatureInsights(req, res, next) {
  try {
    const filter = buildDateFilter(req);
    const docs = await Assessment.find({ ...filter, explanationStatus: "available" })
      .select("predictionExplanation")
      .limit(200)
      .lean();

    const map = new Map();
    for (const doc of docs) {
      for (const item of doc.predictionExplanation || []) {
        const key = item.feature_name;
        const curr = map.get(key) || {
          feature_name: key,
          description: item.description,
          sumAbs: 0,
          sumSigned: 0,
          count: 0,
        };
        curr.sumAbs += Math.abs(item.contribution);
        curr.sumSigned += item.contribution;
        curr.count += 1;
        map.set(key, curr);
      }
    }

    const insights = Array.from(map.values())
      .map((v) => ({
        feature_name: v.feature_name,
        description: v.description,
        avg_abs_shap: Number((v.sumAbs / v.count).toFixed(4)),
        avg_signed_shap: Number((v.sumSigned / v.count).toFixed(4)),
        direction: v.sumSigned >= 0 ? "increases_risk" : "decreases_risk",
        explanations_count: v.count,
      }))
      .sort((a, b) => b.avg_abs_shap - a.avg_abs_shap)
      .slice(0, 15);

    return res.json({ success: true, insights });
  } catch (err) {
    return next(err);
  }
}

export async function getModelPerformance(req, res, next) {
  try {
    const mlInfo = await fetchMlModelInfo(req.requestId);
    return res.json({ success: true, modelInfo: mlInfo });
  } catch (err) {
    return next(err);
  }
}

export async function exportAssessmentsCsv(req, res, next) {
  try {
    const filter = buildDateFilter(req);
    if (req.query.riskCategory) {
      filter.riskCategory = String(req.query.riskCategory);
    }

    const items = await Assessment.find(filter)
      .sort({ createdAt: -1 })
      .limit(1000)
      .select("assessmentReference predictionProbability riskCategory decisionThreshold modelName modelVersion explanationStatus featureCoverage createdAt")
      .lean();

    await recordAuditLog({
      userId: req.user._id,
      action: "ANALYTICS_CSV_EXPORTED",
      resourceType: "assessment",
      resourceId: `${items.length}_records`,
      requestId: req.requestId,
    });

    const headers = [
      "AssessmentReference",
      "PredictedProbability",
      "RiskCategory",
      "DecisionThreshold",
      "ModelName",
      "ModelVersion",
      "CoverageCategory",
      "ExplanationStatus",
      "CreatedAt",
    ];
    const rows = items.map((item) =>
      [
        item.assessmentReference,
        item.predictionProbability,
        item.riskCategory,
        item.decisionThreshold,
        item.modelName,
        item.modelVersion,
        item.featureCoverage?.coverage_category || "Limited Feature Coverage",
        item.explanationStatus,
        new Date(item.createdAt).toISOString(),
      ]
        .map(csvEscape)
        .join(",")
    );

    const csv = [headers.join(","), ...rows].join("\n");
    res.setHeader("Content-Type", "text/csv; charset=utf-8");
    res.setHeader("Content-Disposition", 'attachment; filename="arthnirikshan_assessments.csv"');
    return res.send(csv);
  } catch (err) {
    return next(err);
  }
}

export async function getMonitoringSummary(req, res, next) {
  try {
    let mlMetrics = null;
    if (env.mlServiceSecret) {
      try {
        const resp = await axios.get(`${env.mlServiceUrl}/monitoring/metrics`, {
          timeout: 4000,
          headers: { "X-ML-Service-Key": env.mlServiceSecret, "X-Request-Id": req.requestId || "" },
        });
        mlMetrics = resp.data?.metrics || null;
      } catch {
        mlMetrics = null;
      }
    }

    const dbCount = await PredictionMonitoring.countDocuments({});
    let driftBaseline = null;
    try {
      const raw = await fs.readFile(path.join(REPO_ROOT, "ml-project/reports/phase5/drift_baseline.json"), "utf-8");
      driftBaseline = JSON.parse(raw);
    } catch {
      driftBaseline = null;
    }

    return res.json({
      success: true,
      monitoring: {
        mlServiceMetrics: mlMetrics,
        persistedMonitoringEvents: dbCount,
        driftBaselineStatus: driftBaseline ? "Configured" : "Not Generated",
        driftThresholds: driftBaseline?.thresholds || null,
      },
    });
  } catch (err) {
    return next(err);
  }
}

export async function getResponsibleAiSummary(req, res, next) {
  try {
    const [fairnessRaw, coverageRaw] = await Promise.all([
      fs.readFile(path.join(REPO_ROOT, "ml-project/reports/phase5/fairness_summary.json"), "utf-8").catch(() => null),
      fs.readFile(path.join(REPO_ROOT, "ml-project/reports/phase5/feature_coverage_summary.json"), "utf-8").catch(() => null),
    ]);

    return res.json({
      success: true,
      fairness: fairnessRaw ? JSON.parse(fairnessRaw) : null,
      featureCoverageAudit: coverageRaw ? JSON.parse(coverageRaw) : null,
    });
  } catch (err) {
    return next(err);
  }
}
