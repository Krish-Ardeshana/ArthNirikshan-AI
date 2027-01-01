import crypto from "crypto";
import { Applicant } from "../models/Applicant.js";
import { Assessment } from "../models/Assessment.js";
import { PredictionMonitoring } from "../models/PredictionMonitoring.js";
import { recordAuditLog } from "../services/auditService.js";
import { fetchMlModelInfo, requestMlPrediction } from "../services/mlServiceClient.js";
import { validateAssessmentInput } from "../validators/assessmentValidator.js";

export async function createAssessment(req, res, next) {
  try {
    const validated = validateAssessmentInput(req.body);
    if (validated.error) return res.status(400).json({ success: false, message: validated.error });

    const isRawMode = validated.mode === "raw_features";
    const formInput = validated.data || null;
    const rawFeatures = validated.rawFeatures || null;

    const assessmentReference = `ASM-${Date.now().toString(36).toUpperCase()}-${crypto.randomBytes(2).toString("hex").toUpperCase()}`;
    const applicantReference = `APP-${crypto.randomBytes(3).toString("hex").toUpperCase()}`;

    const mlResult = await requestMlPrediction({
      assessmentReference,
      applicantForm: formInput,
      rawFeatures,
      requestId: req.requestId,
    });

    const srcObj = isRawMode ? rawFeatures : formInput;
    const ageVal = Number(isRawMode ? (srcObj.AGE_YEARS ?? (-Number(srcObj.DAYS_BIRTH || -12775) / 365.25)) : srcObj.age_years);
    const genderVal = ["M", "F", "XNA"].includes(String(isRawMode ? srcObj.CODE_GENDER : srcObj.code_gender))
      ? String(isRawMode ? srcObj.CODE_GENDER : srcObj.code_gender)
      : "XNA";

    const applicant = await Applicant.create({
      userId: req.user._id,
      applicantReference,
      applicantProfile: {
        ageYears: Math.min(100, Math.max(18, Number.isFinite(ageVal) ? Math.round(ageVal) : 35)),
        codeGender: genderVal,
        nameEducationType: String((isRawMode ? srcObj.NAME_EDUCATION_TYPE : srcObj.name_education_type) || "Secondary / secondary special"),
      },
      employmentDetails: {
        isEmployed: isRawMode ? Number(srcObj.EMPLOYMENT_DAYS_ANOMALY || 0) === 0 : srcObj.is_employed,
        employmentYears: Math.max(0, Number(isRawMode ? (srcObj.EMPLOYMENT_YEARS || 0) : srcObj.employment_years) || 0),
        nameIncomeType: String((isRawMode ? srcObj.NAME_INCOME_TYPE : srcObj.name_income_type) || "Working"),
        occupationType: (isRawMode ? srcObj.OCCUPATION_TYPE : srcObj.occupation_type) || null,
      },
      financialDetails: {
        amtIncomeTotal: Math.max(1, Number(isRawMode ? srcObj.AMT_INCOME_TOTAL : srcObj.amt_income_total) || 100000),
        amtCredit: Math.max(1, Number(isRawMode ? srcObj.AMT_CREDIT : srcObj.amt_credit) || 100000),
        amtAnnuity: Math.max(1, Number(isRawMode ? srcObj.AMT_ANNUITY : srcObj.amt_annuity) || 10000),
        amtGoodsPrice: Number(isRawMode ? srcObj.AMT_GOODS_PRICE : srcObj.amt_goods_price) || null,
        nameContractType: String((isRawMode ? srcObj.NAME_CONTRACT_TYPE : srcObj.name_contract_type) || "Cash loans"),
        extSource1: (isRawMode ? srcObj.EXT_SOURCE_1 : srcObj.ext_source_1) ?? null,
        extSource2: (isRawMode ? srcObj.EXT_SOURCE_2 : srcObj.ext_source_2) ?? null,
        extSource3: (isRawMode ? srcObj.EXT_SOURCE_3 : srcObj.ext_source_3) ?? null,
      },
      householdDetails: {
        nameFamilyStatus: String((isRawMode ? srcObj.NAME_FAMILY_STATUS : srcObj.name_family_status) || "Married"),
        cntChildren: Math.max(0, Math.round(Number(isRawMode ? (srcObj.CNT_CHILDREN || 0) : srcObj.cnt_children) || 0)),
        cntFamMembers: Math.max(1, Number(isRawMode ? (srcObj.CNT_FAM_MEMBERS || 1) : srcObj.cnt_fam_members) || 1),
        flagOwnCar: String((isRawMode ? srcObj.FLAG_OWN_CAR : srcObj.flag_own_car) || "N") === "Y" ? "Y" : "N",
        ownCarAge: (isRawMode ? srcObj.OWN_CAR_AGE : srcObj.own_car_age) ?? null,
        flagOwnRealty: String((isRawMode ? srcObj.FLAG_OWN_REALTY : srcObj.flag_own_realty) || "Y") === "Y" ? "Y" : "N",
        nameHousingType: String((isRawMode ? srcObj.NAME_HOUSING_TYPE : srcObj.name_housing_type) || "House / apartment"),
      },
    });

    const assessment = await Assessment.create({
      userId: req.user._id,
      applicantId: applicant._id,
      assessmentReference,
      inputFeatures: isRawMode ? rawFeatures : formInput,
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
