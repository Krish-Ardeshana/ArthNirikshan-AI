# ArthNirikshan AI — Responsible AI Policy

- **Human-in-the-Loop:** Model probabilities and risk categories are decision-support indicators; no loan is automatically approved or rejected.
- **Fairness Auditing:** `src/modeling/fairness_audit.py` audits demographic and socioeconomic groups on holdout validation data (`reports/phase5/fairness_audit_report.md`).
- **Protected Attributes:** Protected attributes are audited for disparity monitoring and must never be used to automate adverse credit decisions.
- **Transparency:** Every prediction reports `feature_coverage` and displays a reliability warning when historical credit records are unavailable.
