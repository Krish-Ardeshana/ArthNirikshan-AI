# ArthNirikshan AI — Phase 1 EDA Report

## 1. Dataset Dimensions
- `application_train.csv`: 307,511 rows x 122 columns
- `application_test.csv`: 48,744 rows x 121 columns

## 2. Target Distribution & Class Imbalance
- `TARGET = 0` (No payment difficulties): 282,686 (91.93%)
- `TARGET = 1` (Payment difficulties): 24,825 (8.07%)
- Imbalance Ratio (0 : 1): **11.39 : 1**

## 3. Missing Value Summary
- Columns with missing values: **67** out of 122
- Columns with >50% missing values: **41**

## 4. Key Numerical & Correlation Findings
- `EXT_SOURCE_1`, `EXT_SOURCE_2`, and `EXT_SOURCE_3` show the strongest negative correlation with `TARGET`.
- `DAYS_BIRTH` (younger applicants show higher default rates) and `REGION_RATING_CLIENT` show positive correlation with `TARGET`.
- `DAYS_EMPLOYED` contains `55,374` sentinel entries (`365243`) that must be handled before computing employment duration.

## 5. Categorical Findings
- Default rates vary notably across `NAME_INCOME_TYPE`, `NAME_EDUCATION_TYPE`, `OCCUPATION_TYPE`, and `CODE_GENDER`.

## 6. Auxiliary Dataset Overview (One-to-Many Relationships)
- `bureau.csv`: 1,716,428 rows x 17 cols | Keys: SK_ID_CURR, SK_ID_BUREAU
- `bureau_balance.csv`: 27,299,925 rows x 3 cols | Keys: SK_ID_BUREAU
- `previous_application.csv`: 1,670,214 rows x 37 cols | Keys: SK_ID_CURR, SK_ID_PREV
- `installments_payments.csv`: 13,605,401 rows x 8 cols | Keys: SK_ID_CURR, SK_ID_PREV
- `POS_CASH_balance.csv`: 10,001,358 rows x 8 cols | Keys: SK_ID_CURR, SK_ID_PREV
- `credit_card_balance.csv`: 3,840,312 rows x 23 cols | Keys: SK_ID_CURR, SK_ID_PREV

## 7. Potential Feature Engineering Opportunities (Phase 2+)
- Financial ratios: credit-to-income, annuity-to-income, credit-to-goods-price.
- Aggregated historical credit & payment features grouped by `SK_ID_CURR` from auxiliary tables.
- `EXT_SOURCE` composite features (mean, min, max, std, missing count).
- Explicit sentinel handling for `DAYS_EMPLOYED == 365243`.

## 8. Data Quality Issues
- Class imbalance requires stratified validation and appropriate metrics (ROC-AUC, PR-AUC) in Phase 2+.
- High missingness in housing/building normalized features (~50–70% missing).
- Extreme income outliers (retained during EDA).