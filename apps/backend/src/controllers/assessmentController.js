import crypto from "crypto";
import { Applicant } from "../models/Applicant.js";
import { Assessment } from "../models/Assessment.js";
import { PredictionMonitoring } from "../models/PredictionMonitoring.js";
import { recordAuditLog } from "../services/auditService.js";
import { fetchMlModelInfo, requestMlPrediction } from "../services/mlServiceClient.js";
import { validateAssessmentInput } from "../validators/assessmentValidator.js";

export async function createAssessment(req, res, next) {
  try {
    const { error, data: formInput } = validateAssessmentInput(req.body);
    if (error) return res.status(400).json({ success: false, message: error });

    const assessmentReference = `ASM-${Date.now().toString(36).toUpperCase()}-${crypto.randomBytes(2).toString("hex").toUpperCase()}`;
    const applicantReference = `APP-${crypto.randomBytes(3).toString("hex").toUpperCase()}`;

    const mlResult = await requestMlPrediction({
      assessmentReference,
      applicantForm: formInput,
      requestId: req.requestId,
    });

    const applicant = await Applicant.create({
      userId: req.user._id,
      applicantReference,
      applicantProfile: {
        ageYears: formInput.age_years,
        codeGender: formInput.code_gender,
        nameEducationType: formInput.name_education_type,
      },
      employmentDetails: {
        isEmployed: formInput.is_employed,
        employmentYears: formInput.employment_years,
        nameIncomeType: formInput.name_income_type,
        occupationType: formInput.occupation_type,
      },
      financialDetails: {
        amtIncomeTotal: formInput.amt_income_total,
        amtCredit: formInput.amt_credit,
        amtAnnuity: formInput.amt_annuity,
        amtGoodsPrice: formInput.amt_goods_price,
        nameContractType: formInput.name_contract_type,
        extSource1: formInput.ext_source_1,
        extSource2: formInput.ext_source_2,
        extSource3: formInput.ext_source_3,
      },
      householdDetails: {
        nameFamilyStatus: formInput.name_family_status,
        cntChildren: formInput.cnt_children,
        cntFamMembers: formInput.cnt_fam_members,
        flagOwnCar: formInput.flag_own_car,
        ownCarAge: formInput.own_car_age,
        flagOwnRealty: formInput.flag_own_realty,
        nameHousingType: formInput.name_housing_type,
      },
    });

    const assessment = await Assessment.create({
      userId: req.user._id,
      applicantId: applicant._id,
      assessmentReference,
      inputFeatures: formInput,
      predictionProbability: mlResult.prediction_probability,
      riskCategory: mlResult.risk_category,
      decisionThreshold: mlResult.decision_threshold,
      modelVersion: mlResult.model_version,
      modelName: mlResult.model_name,
      explanationStatus: mlResult.explanation_status || "unavailable",
      predictionExplanation: mlResult.explanation || [],
      featureCoverage: mlResult.feature_coverage || {},
      disclaimer: mlResult.disclaimer,
      status: "completed",
    });

    await Promise.all([
      PredictionMonitoring.create({
        modelVersion: mlResult.model_version,
        predictionProbability: mlResult.prediction_probability,
        riskCategory: mlResult.risk_category,
        featureCoverage: {
          coverageRatio: mlResult.feature_coverage?.coverage_ratio || 0,
          coverageCategory: mlResult.feature_coverage?.coverage_category || "Limited Feature Coverage",
        },
        requestStatus: "success",
      }).catch(() => null),
      recordAuditLog({
        userId: req.user._id,
        action: "ASSESSMENT_CREATED",
        resourceType: "assessment",
        resourceId: assessment._id,
        requestId: req.requestId,
      }),
    ]);

    return res.status(201).json({ success: true, assessment });
  } catch (err) {
    return next(err);
  }
}

export async function listAssessments(req, res, next) {
  try {
    const page = Math.max(1, Number(req.query.page || 1));
    const limit = Math.min(50, Math.max(1, Number(req.query.limit || 10)));
    const search = typeof req.query.search === "string" ? req.query.search.trim() : "";
    const riskCategory = typeof req.query.riskCategory === "string" ? req.query.riskCategory.trim() : "";
    const sortBy = req.query.sortBy === "predictionProbability" ? "predictionProbability" : "createdAt";
    const sortOrder = req.query.sortOrder === "asc" ? 1 : -1;

    const filter = { userId: req.user._id };
    if (riskCategory) {
      filter.riskCategory = riskCategory;
    }
    if (search) {
      filter.assessmentReference = { $regex: search.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), $options: "i" };
    }
    if (req.query.startDate || req.query.endDate) {
      filter.createdAt = {};
      if (req.query.startDate) filter.createdAt.$gte = new Date(req.query.startDate);
      if (req.query.endDate) filter.createdAt.$lte = new Date(req.query.endDate);
    }

    const [items, total] = await Promise.all([
      Assessment.find(filter)
        .sort({ [sortBy]: sortOrder })
        .skip((page - 1) * limit)
        .limit(limit)
        .lean(),
      Assessment.countDocuments(filter),
    ]);

    return res.json({
      success: true,
      items,
      pagination: {
        page,
        limit,
        total,
        totalPages: Math.max(1, Math.ceil(total / limit)),
      },
    });
  } catch (err) {
    return next(err);
  }
}

export async function getAssessmentById(req, res, next) {
  try {
    const assessment = await Assessment.findOne({
      _id: req.params.id,
      userId: req.user._id,
    }).lean();

    if (!assessment) {
      return res.status(404).json({ success: false, message: "Assessment not found." });
    }
    return res.json({ success: true, assessment });
  } catch (err) {
    return next(err);
  }
}

export async function deleteAssessment(req, res, next) {
  try {
    const deleted = await Assessment.findOneAndDelete({
      _id: req.params.id,
      userId: req.user._id,
    });
    if (!deleted) {
      return res.status(404).json({ success: false, message: "Assessment not found." });
    }

    await recordAuditLog({
      userId: req.user._id,
      action: "ASSESSMENT_DELETED",
      resourceType: "assessment",
      resourceId: deleted._id,
      requestId: req.requestId,
    });

    return res.json({ success: true, message: "Assessment deleted." });
  } catch (err) {
    return next(err);
  }
}

export async function getDashboardSummary(req, res, next) {
  try {
    const userId = req.user._id;
    const [stats, distribution, recent, mlInfo] = await Promise.all([
      Assessment.aggregate([
        { $match: { userId } },
        {
          $group: {
            _id: null,
            totalAssessments: { $sum: 1 },
            averageProbability: { $avg: "$predictionProbability" },
          },
        },
      ]),
      Assessment.aggregate([
        { $match: { userId } },
        { $group: { _id: "$riskCategory", count: { $sum: 1 } } },
      ]),
      Assessment.find({ userId }).sort({ createdAt: -1 }).limit(5).lean(),
      fetchMlModelInfo(req.requestId),
    ]);

    const summary = stats[0] || { totalAssessments: 0, averageProbability: 0 };
    return res.json({
      success: true,
      summary: {
        totalAssessments: summary.totalAssessments,
        averageProbability: Number((summary.averageProbability || 0).toFixed(4)),
        riskDistribution: distribution.map((d) => ({ category: d._id, count: d.count })),
        recentAssessments: recent,
        modelInfo: mlInfo,
      },
    });
  } catch (err) {
    return next(err);
  }
}
