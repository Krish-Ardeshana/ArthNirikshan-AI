# ArthNirikshan AI — ML Feature Contract

## Model Artifact
- **Model:** `lightgbm` (`v1.0.0`), serialized in `models/best_model/best_model.joblib`
- **Expected Input Features:** `220` features (`models/best_model/feature_names.json`)

## Two Supported Input Modes (`apps/ml-service/app/services/feature_mapper.py`)
1. **`applicant_form`:** Maps the 7-section user assessment form into Home Credit raw + engineered application features (`AGE_YEARS`, `EMPLOYMENT_YEARS`, `EMPLOYMENT_DAYS_ANOMALY`, `CREDIT_TO_INCOME`, `ANNUITY_TO_INCOME`, `GOODS_PRICE_TO_CREDIT`, `CREDIT_TO_EMPLOYMENT`, `INCOME_PER_PERSON`, `CREDIT_PER_PERSON`, `ANNUITY_PER_PERSON`, `EXT_SOURCE_MEAN/MIN/MAX/STD/MISSING_COUNT`).
2. **`historical_record`:** Accepts full or partial Home Credit feature dictionaries (`raw_features`) and rejects unexpected feature names.

## Missing Historical Feature Policy
- Historical auxiliary features (credit bureau, previous applications, installments, POS, credit card) that are not available from the applicant form are **never** silently zero-filled.
- They are preserved as `NaN` so the fitted Phase 3 `SimpleImputer(strategy="median")` / `"MISSING"` pipeline handles them consistently.
- Every `/predict` response reports `feature_coverage` (`provided_features_count`, `total_model_features`, `coverage_ratio`, `note`) and a non-decision disclaimer.
