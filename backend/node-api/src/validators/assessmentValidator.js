const VALID_GENDERS = new Set(["M", "F", "XNA"]);

export function validateAssessmentInput(body) {
  if (!body || typeof body !== "object") {
    return { error: "Request body must be a JSON object." };
  }

  if (body.raw_features !== undefined) {
    if (!body.raw_features || typeof body.raw_features !== "object" || Array.isArray(body.raw_features)) {
      return { error: "raw_features must be a JSON object mapping feature names to values." };
    }
    const keys = Object.keys(body.raw_features);
    if (keys.length === 0 || keys.length > 250) {
      return { error: "raw_features must contain between 1 and 250 features." };
    }
    return { mode: "raw_features", rawFeatures: body.raw_features };
  }

  const ageYears = Number(body.age_years);
  const codeGender = String(body.code_gender || "").trim().toUpperCase();
  const amtIncomeTotal = Number(body.amt_income_total);
  const amtCredit = Number(body.amt_credit);
  const amtAnnuity = Number(body.amt_annuity);

  if (!Number.isFinite(ageYears) || ageYears < 18 || ageYears > 100) {
    return { error: "age_years must be between 18 and 100." };
  }
  if (!VALID_GENDERS.has(codeGender)) {
    return { error: "code_gender must be 'M', 'F', or 'XNA'." };
  }
  if (!Number.isFinite(amtIncomeTotal) || amtIncomeTotal <= 0) {
    return { error: "amt_income_total must be greater than 0." };
  }
  if (!Number.isFinite(amtCredit) || amtCredit <= 0) {
    return { error: "amt_credit must be greater than 0." };
  }
  if (!Number.isFinite(amtAnnuity) || amtAnnuity <= 0) {
    return { error: "amt_annuity must be greater than 0." };
  }

  const isEmployed = body.is_employed !== undefined ? Boolean(body.is_employed) : true;
  const employmentYears = Number(body.employment_years ?? 0);
  if (!Number.isFinite(employmentYears) || employmentYears < 0 || employmentYears > 70) {
    return { error: "employment_years must be between 0 and 70." };
  }

  const cntChildren = Number(body.cnt_children ?? 0);
  const cntFamMembers = Number(body.cnt_fam_members ?? 1);
  if (!Number.isInteger(cntChildren) || cntChildren < 0 || cntChildren > 20) {
    return { error: "cnt_children must be an integer between 0 and 20." };
  }
  if (!Number.isFinite(cntFamMembers) || cntFamMembers < 1 || cntFamMembers > 25) {
    return { error: "cnt_fam_members must be between 1 and 25." };
  }

  const sanitized = {
    age_years: ageYears,
    code_gender: codeGender,
    name_education_type: String(body.name_education_type || "Secondary / secondary special"),
    is_employed: isEmployed,
    employment_years: employmentYears,
    name_income_type: String(body.name_income_type || "Working"),
    occupation_type: body.occupation_type ? String(body.occupation_type) : null,
    amt_income_total: amtIncomeTotal,
    name_contract_type: String(body.name_contract_type || "Cash loans"),
    amt_credit: amtCredit,
    amt_annuity: amtAnnuity,
    amt_goods_price: body.amt_goods_price ? Number(body.amt_goods_price) : amtCredit,
    ext_source_1: body.ext_source_1 !== undefined && body.ext_source_1 !== null && body.ext_source_1 !== "" ? Number(body.ext_source_1) : null,
    ext_source_2: body.ext_source_2 !== undefined && body.ext_source_2 !== null && body.ext_source_2 !== "" ? Number(body.ext_source_2) : null,
    ext_source_3: body.ext_source_3 !== undefined && body.ext_source_3 !== null && body.ext_source_3 !== "" ? Number(body.ext_source_3) : null,
    name_family_status: String(body.name_family_status || "Married"),
    cnt_children: cntChildren,
    cnt_fam_members: cntFamMembers,
    flag_own_car: String(body.flag_own_car || "N").toUpperCase() === "Y" ? "Y" : "N",
    own_car_age: body.own_car_age !== undefined && body.own_car_age !== null && body.own_car_age !== "" ? Number(body.own_car_age) : null,
    flag_own_realty: String(body.flag_own_realty || "Y").toUpperCase() === "Y" ? "Y" : "N",
    name_housing_type: String(body.name_housing_type || "House / apartment"),
  };

  return { data: sanitized };
}
