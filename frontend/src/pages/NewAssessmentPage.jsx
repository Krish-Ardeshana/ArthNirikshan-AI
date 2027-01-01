import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { assessmentApi } from "../services/api.js";

const INITIAL_FORM = {
  age_years: 34,
  code_gender: "F",
  name_education_type: "Higher education",
  is_employed: true,
  employment_years: 5,
  name_income_type: "Working",
  occupation_type: "Core staff",
  amt_income_total: 180000,
  name_contract_type: "Cash loans",
  amt_credit: 450000,
  amt_annuity: 24000,
  amt_goods_price: 450000,
  ext_source_1: "",
  ext_source_2: "0.62",
  ext_source_3: "0.55",
  name_family_status: "Married",
  cnt_children: 0,
  cnt_fam_members: 2,
  flag_own_car: "N",
  own_car_age: "",
  flag_own_realty: "Y",
  name_housing_type: "House / apartment",
};

export function NewAssessmentPage() {
  const [inputMode, setInputMode] = useState("form");
  const [rawJsonText, setRawJsonText] = useState("");
  const [form, setForm] = useState(INITIAL_FORM);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const navigate = useNavigate();

  const updateField = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));

  const handleJsonFileUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => setRawJsonText(String(reader.result || ""));
    reader.readAsText(file);
  };

  const handleRawSubmit = async (e) => {
    e.preventDefault();
    setError("");
    let parsed;
    try {
      parsed = JSON.parse(rawJsonText);
    } catch {
      return setError("Invalid JSON format. Please provide a valid 220-feature JSON object.");
    }
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return setError("JSON must be an object mapping feature names to values.");
    }
    setSubmitting(true);
    try {
      const res = await assessmentApi.create({ raw_features: parsed });
      navigate(`/assessments/${res.assessment._id}`, { state: { assessment: res.assessment } });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (Number(form.age_years) < 18 || Number(form.age_years) > 100) {
      return setError("Applicant age must be between 18 and 100 years.");
    }
    if (Number(form.amt_income_total) <= 0 || Number(form.amt_credit) <= 0 || Number(form.amt_annuity) <= 0) {
      return setError("Income, credit amount, and annuity must be positive numbers.");
    }

    setSubmitting(true);
    try {
      const payload = {
        ...form,
        age_years: Number(form.age_years),
        employment_years: form.is_employed ? Number(form.employment_years || 0) : 0,
        amt_income_total: Number(form.amt_income_total),
        amt_credit: Number(form.amt_credit),
        amt_annuity: Number(form.amt_annuity),
        amt_goods_price: form.amt_goods_price ? Number(form.amt_goods_price) : Number(form.amt_credit),
        ext_source_1: form.ext_source_1 !== "" ? Number(form.ext_source_1) : null,
        ext_source_2: form.ext_source_2 !== "" ? Number(form.ext_source_2) : null,
        ext_source_3: form.ext_source_3 !== "" ? Number(form.ext_source_3) : null,
        cnt_children: Number(form.cnt_children),
        cnt_fam_members: Number(form.cnt_fam_members),
        own_car_age: form.flag_own_car === "Y" && form.own_car_age !== "" ? Number(form.own_car_age) : null,
      };
      const res = await assessmentApi.create(payload);
      navigate(`/assessments/${res.assessment._id}`, { state: { assessment: res.assessment } });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ maxWidth: 920, margin: "0 auto" }}>
      <h1 style={{ marginBottom: 6 }}>New Credit Risk Assessment</h1>
      <p className="form-hint" style={{ marginBottom: 16 }}>
        Choose between the 7-section applicant form (37 features) or Full 220-Feature Credit Profile JSON for full model discrimination.
      </p>

      <div style={{ display: "flex", gap: 10, marginBottom: 20, flexWrap: "wrap" }}>
        <button
          type="button"
          className={`btn ${inputMode === "form" ? "btn-primary" : "btn-secondary"}`}
          onClick={() => setInputMode("form")}
        >
          7-Section Applicant Form (37 Features)
        </button>
        <button
          type="button"
          className={`btn ${inputMode === "raw" ? "btn-primary" : "btn-secondary"}`}
          onClick={() => setInputMode("raw")}
        >
          Full 220-Feature Credit Profile (JSON)
        </button>
      </div>

      {error && <div className="alert-error">{error}</div>}

      {inputMode === "raw" ? (
        <form onSubmit={handleRawSubmit} className="card" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <h3>Full 220-Feature Credit Profile (JSON Upload or Paste)</h3>
          <p className="form-hint">
            Upload a 220-feature JSON file (e.g., generated via <code>ml-project/src/export_sample_record.py</code>) or paste JSON below to evaluate with full bureau, previous-loan, installment, POS, and credit-card history.
          </p>
          <div className="form-group">
            <label className="form-label" htmlFor="rawJsonFile">Upload JSON File</label>
            <input id="rawJsonFile" type="file" accept=".json,application/json" onChange={handleJsonFileUpload} />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="rawJsonText">Feature JSON Payload</label>
            <textarea
              id="rawJsonText"
              className="form-input"
              rows={12}
              value={rawJsonText}
              onChange={(e) => setRawJsonText(e.target.value)}
              placeholder='{"AMT_INCOME_TOTAL": 180000, "AMT_CREDIT": 450000, ...}'
              required
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? "Running Full 220-Feature ML Assessment..." : "Submit Full 220-Feature Assessment"}
          </button>
        </form>
      ) : (
      <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        <div className="card">
          <h3 style={{ marginBottom: 14 }}>1. Personal Information</h3>
          <div className="grid-3">
            <div className="form-group">
              <label className="form-label" htmlFor="age_years">Age (Years)</label>
              <input id="age_years" type="number" min="18" max="100" className="form-input" value={form.age_years} onChange={(e) => updateField("age_years", e.target.value)} required />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="code_gender">Gender</label>
              <select id="code_gender" className="form-select" value={form.code_gender} onChange={(e) => updateField("code_gender", e.target.value)}>
                <option value="F">Female (F)</option>
                <option value="M">Male (M)</option>
                <option value="XNA">Not Specified (XNA)</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="name_education_type">Education Level</label>
              <select id="name_education_type" className="form-select" value={form.name_education_type} onChange={(e) => updateField("name_education_type", e.target.value)}>
                <option value="Higher education">Higher education</option>
                <option value="Secondary / secondary special">Secondary / secondary special</option>
                <option value="Incomplete higher">Incomplete higher</option>
                <option value="Lower secondary">Lower secondary</option>
              </select>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: 14 }}>2. Employment Information</h3>
          <div className="grid-3">
            <div className="form-group">
              <label className="form-label" htmlFor="is_employed">Employment Status</label>
              <select id="is_employed" className="form-select" value={String(form.is_employed)} onChange={(e) => updateField("is_employed", e.target.value === "true")}>
                <option value="true">Employed</option>
                <option value="false">Unemployed / Pensioner</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="employment_years">Employment Duration (Years)</label>
              <input id="employment_years" type="number" step="0.5" min="0" max="70" className="form-input" value={form.employment_years} onChange={(e) => updateField("employment_years", e.target.value)} disabled={!form.is_employed} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="name_income_type">Income Type</label>
              <select id="name_income_type" className="form-select" value={form.name_income_type} onChange={(e) => updateField("name_income_type", e.target.value)}>
                <option value="Working">Working</option>
                <option value="Commercial associate">Commercial associate</option>
                <option value="State servant">State servant</option>
                <option value="Pensioner">Pensioner</option>
                <option value="Unemployed">Unemployed</option>
              </select>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: 14 }}>3. Income Information</h3>
          <div className="grid-2">
            <div className="form-group">
              <label className="form-label" htmlFor="amt_income_total">Total Annual Income</label>
              <input id="amt_income_total" type="number" min="1" className="form-input" value={form.amt_income_total} onChange={(e) => updateField("amt_income_total", e.target.value)} required />
              <span className="form-hint">Gross annual income used for debt-to-income ratios</span>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="occupation_type">Occupation</label>
              <input id="occupation_type" className="form-input" value={form.occupation_type} onChange={(e) => updateField("occupation_type", e.target.value)} placeholder="e.g., Core staff, Managers" />
            </div>
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: 14 }}>4. Loan Information</h3>
          <div className="grid-4">
            <div className="form-group">
              <label className="form-label" htmlFor="name_contract_type">Contract Type</label>
              <select id="name_contract_type" className="form-select" value={form.name_contract_type} onChange={(e) => updateField("name_contract_type", e.target.value)}>
                <option value="Cash loans">Cash loans</option>
                <option value="Revolving loans">Revolving loans</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="amt_credit">Credit Amount</label>
              <input id="amt_credit" type="number" min="1" className="form-input" value={form.amt_credit} onChange={(e) => updateField("amt_credit", e.target.value)} required />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="amt_annuity">Loan Annuity (Annual)</label>
              <input id="amt_annuity" type="number" min="1" className="form-input" value={form.amt_annuity} onChange={(e) => updateField("amt_annuity", e.target.value)} required />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="amt_goods_price">Goods Price</label>
              <input id="amt_goods_price" type="number" min="1" className="form-input" value={form.amt_goods_price} onChange={(e) => updateField("amt_goods_price", e.target.value)} />
            </div>
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: 14 }}>5. Existing Financial Obligations & External Scores</h3>
          <p className="form-hint" style={{ marginBottom: 12 }}>
            Normalized external credit bureau scores (0.0 to 1.0, leave blank if unavailable).
          </p>
          <div className="grid-3">
            <div className="form-group">
              <label className="form-label" htmlFor="ext_source_1">External Score 1</label>
              <input id="ext_source_1" type="number" step="0.01" min="0" max="1" className="form-input" value={form.ext_source_1} onChange={(e) => updateField("ext_source_1", e.target.value)} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="ext_source_2">External Score 2</label>
              <input id="ext_source_2" type="number" step="0.01" min="0" max="1" className="form-input" value={form.ext_source_2} onChange={(e) => updateField("ext_source_2", e.target.value)} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="ext_source_3">External Score 3</label>
              <input id="ext_source_3" type="number" step="0.01" min="0" max="1" className="form-input" value={form.ext_source_3} onChange={(e) => updateField("ext_source_3", e.target.value)} />
            </div>
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: 14 }}>6. Family & Household Information</h3>
          <div className="grid-3">
            <div className="form-group">
              <label className="form-label" htmlFor="name_family_status">Family Status</label>
              <select id="name_family_status" className="form-select" value={form.name_family_status} onChange={(e) => updateField("name_family_status", e.target.value)}>
                <option value="Married">Married</option>
                <option value="Single / not married">Single / not married</option>
                <option value="Civil marriage">Civil marriage</option>
                <option value="Separated">Separated</option>
                <option value="Widow">Widow</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="cnt_children">Number of Children</label>
              <input id="cnt_children" type="number" min="0" max="20" className="form-input" value={form.cnt_children} onChange={(e) => updateField("cnt_children", e.target.value)} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="cnt_fam_members">Family Members Count</label>
              <input id="cnt_fam_members" type="number" min="1" max="25" className="form-input" value={form.cnt_fam_members} onChange={(e) => updateField("cnt_fam_members", e.target.value)} />
            </div>
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: 14 }}>7. Property & Asset Information</h3>
          <div className="grid-4">
            <div className="form-group">
              <label className="form-label" htmlFor="flag_own_realty">Owns Real Estate</label>
              <select id="flag_own_realty" className="form-select" value={form.flag_own_realty} onChange={(e) => updateField("flag_own_realty", e.target.value)}>
                <option value="Y">Yes (Y)</option>
                <option value="N">No (N)</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="flag_own_car">Owns Car</label>
              <select id="flag_own_car" className="form-select" value={form.flag_own_car} onChange={(e) => updateField("flag_own_car", e.target.value)}>
                <option value="N">No (N)</option>
                <option value="Y">Yes (Y)</option>
              </select>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="own_car_age">Car Age (Years)</label>
              <input id="own_car_age" type="number" min="0" max="80" className="form-input" value={form.own_car_age} onChange={(e) => updateField("own_car_age", e.target.value)} disabled={form.flag_own_car !== "Y"} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="name_housing_type">Housing Type</label>
              <select id="name_housing_type" className="form-select" value={form.name_housing_type} onChange={(e) => updateField("name_housing_type", e.target.value)}>
                <option value="House / apartment">House / apartment</option>
                <option value="With parents">With parents</option>
                <option value="Municipal apartment">Municipal apartment</option>
                <option value="Rented apartment">Rented apartment</option>
              </select>
            </div>
          </div>
        </div>

        <button type="submit" className="btn btn-primary" style={{ padding: "14px 24px", fontSize: "1rem" }} disabled={submitting}>
          {submitting ? "Running ML Risk Assessment..." : "Submit Credit Risk Assessment"}
        </button>
      </form>
      )}
    </div>
  );
}
