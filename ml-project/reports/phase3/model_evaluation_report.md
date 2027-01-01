# ArthNirikshan AI — Phase 3 Model Evaluation Report

## 1. Model Comparison (Validation Set, Default Threshold = 0.50)

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | Balanced Acc | Specificity | Brier | Log Loss | Train (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| lightgbm | 0.2859 | 0.7865 | 0.1960 | 0.6717 | 0.3035 | 0.7149 | 0.7580 | 0.1665 | 0.5016 | 16.81 |
| xgboost | 0.2818 | 0.7846 | 0.1916 | 0.6806 | 0.2991 | 0.7142 | 0.7479 | 0.1740 | 0.5222 | 16.65 |
| logistic_regression | 0.2628 | 0.7721 | 0.5649 | 0.0298 | 0.0566 | 0.5139 | 0.9980 | 0.0668 | 0.2417 | 4.54 |
| random_forest | 0.2403 | 0.7564 | 0.1795 | 0.6324 | 0.2797 | 0.6893 | 0.7462 | 0.1867 | 0.5585 | 11.21 |

## 2. Best Model Selection
- **Selected Model:** `lightgbm`
- **Rationale:** Selected 'lightgbm' based on highest validation PR-AUC (0.2859) and ROC-AUC (0.7865). Runner-up 'xgboost' achieved PR-AUC=0.2818 (gap=0.0041).

## 3. Threshold Optimization Summary
- **Default (0.50):** Precision=0.1960, Recall=0.6717, F1=0.3035
- **Best F1 (0.65):** Precision=0.2677, Recall=0.4608, F1=0.3386
- **Cost-Sensitive (0.50):** Expected Cost=29980 (FN cost=10.0, FP cost=1.0)

## 4. Probability Calibration
- **Recommended Calibration:** `isotonic`
- **Original:** Brier=0.1665, LogLoss=0.5016
- **Sigmoid:** Brier=0.0658, LogLoss=0.2369
- **Isotonic:** Brier=0.0657, LogLoss=0.2368