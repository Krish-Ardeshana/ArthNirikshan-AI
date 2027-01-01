import axios from "axios";
import { env } from "../config/env.js";
import { logger } from "../utils/logger.js";

const RETRYABLE_CODES = new Set(["ECONNRESET", "ETIMEDOUT", "ECONNABORTED"]);

function validateMlResponse(data) {
  if (!data || data.success !== true) {
    throw new Error("ML service returned unsuccessful prediction payload.");
  }
  const prob = Number(data.prediction_probability);
  if (!Number.isFinite(prob) || prob < 0 || prob > 1) {
    throw new Error("ML service returned out-of-range prediction_probability.");
  }
  if (!data.risk_category || !data.model_version) {
    throw new Error("ML service response missing required fields.");
  }
  return data;
}

export async function requestMlPrediction({ assessmentReference, applicantForm = null, rawFeatures = null, requestId }) {
  if (!env.mlServiceSecret) {
    const err = new Error("ML_SERVICE_SECRET is not configured.");
    err.statusCode = 503;
    throw err;
  }

  const payload = {
    assessment_reference: assessmentReference,
    ...(rawFeatures ? { raw_features: rawFeatures } : { applicant_form: applicantForm }),
    metadata: { request_id: requestId },
  };

  let lastErr;
  for (let attempt = 1; attempt <= 2; attempt += 1) {
    try {
      const response = await axios.post(`${env.mlServiceUrl}/predict`, payload, {
        timeout: env.mlRequestTimeoutMs,
        headers: {
          "Content-Type": "application/json",
          "X-ML-Service-Key": env.mlServiceSecret,
          "X-Request-Id": requestId || "",
        },
      });
      return validateMlResponse(response.data);
    } catch (err) {
      lastErr = err;
      const status = err.response?.status;
      const isTransient = RETRYABLE_CODES.has(err.code) || status === 503;
      if (attempt === 1 && isTransient) {
        logger.warn("Transient ML service error, retrying once", { requestId, status, code: err.code });
        continue;
      }
      break;
    }
  }

  const wrapped = new Error(
    lastErr?.response?.data?.detail || lastErr?.message || "ML inference service unavailable."
  );
  wrapped.statusCode = lastErr?.response?.status && lastErr.response.status < 500 ? lastErr.response.status : 502;
  throw wrapped;
}

export async function fetchMlModelInfo(requestId) {
  if (!env.mlServiceSecret) return null;
  try {
    const response = await axios.get(`${env.mlServiceUrl}/model/info`, {
      timeout: 5000,
      headers: {
        "X-ML-Service-Key": env.mlServiceSecret,
        "X-Request-Id": requestId || "",
      },
    });
    return response.data;
  } catch (err) {
    logger.warn("Could not fetch ML model info", { requestId, error: err.message });
    return null;
  }
}
