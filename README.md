# GRC Compliance Toolkit

A lightweight **Governance, Risk and Compliance** toolkit in Python. It takes a control register, a risk register and an audit-evidence tracker, and produces:

- **Framework coverage** for ISO/IEC 27001:2022 Annex A, SOC 2 Trust Services Criteria, NIST CSF 2.0 and **ISO/IEC 42001:2023** (AI management system), from one control set mapped to all four
- **AI governance controls** (AI policy, approved AI tools, impact assessment, AI security testing, AI supplier terms, AI incident communication) mapped to ISO/IEC 42001 Annex A
- **Lessons from real 2025–26 breaches** at banks and IT companies: for each one, what happened, the root cause, the type of solution that would have helped, the concrete improvements, and whether *our* organisation is exposed to the same failure today
- **Risk scoring** on a 5×5 likelihood × impact matrix: inherent risk, plus residual risk based on how well the linked controls are implemented
- **A risk heat map** and a register sorted by residual risk
- **Control gap analysis** that ranks unimplemented controls by how much open risk depends on them
- **Overdue audit evidence**, with days overdue and owner
- **An HTML dashboard** (`reports/grc_dashboard.html`) and a CSV gap report for remediation tracking

It shows the day-to-day work of a GRC analyst: control mapping, risk assessment, treatment tracking, audit readiness, AI governance, and turning breach news into a prioritised improvement plan.

## Lessons from 2025–26 bank and IT-company breaches

[`data/incident_lessons.csv`](data/incident_lessons.csv) holds 10 public incidents, each summarised in plain words with a source link. Every incident links to the controls in our register that address it, so the dashboard answers the board's question after every headline: **"Could this happen to us?"**

| Disclosed | Organisation | Root cause | Solution type |
|---|---|---|---|
| 2025-11 | SitusAMC (vendor to JPMorgan Chase, Citi, Morgan Stanley) | Third-party / supply chain | Third-party risk management |
| 2026-11 | JPMorgan Chase (via third-party providers) | Third-party / supply chain | TPRM + data minimisation |
| 2026-04 | Citizens Financial Group | Third-party vendor (test data) | Test-data masking + vendor oversight |
| 2026-03 | Marquis (technology vendor to banks) | Ransomware at a vendor | Ransomware resilience + TPRM |
| 2026-03 | Lloyds Banking Group | Faulty software update | Secure change management |
| 2026-02 | French FICOBA bank account registry | Unauthorised access | Identity and privileged access management |
| 2026-05 | Community Bank | Employee used an unapproved AI app | AI governance (ISO/IEC 42001) + DLP |
| 2025-09 | FinWise Bank | Former employee kept access | Identity lifecycle management |
| 2025 | Salesforce customer ecosystem | Vishing + third-party OAuth tokens | SaaS security posture + awareness |
| 2025 | Red Hat consulting GitLab | Unauthorised access to code repositories | Secure development + secrets management |

**What the analysis shows for the sample organisation:** it is exposed to 8 of the 10 incidents. Third parties are the most common root cause. The improvements to fund first are security monitoring (CTL-23), ongoing monitoring of critical suppliers (CTL-12) and supplier due diligence (CTL-10).

## AI governance (ISO/IEC 42001)

Eleven AI controls (`AI-01` to `AI-11`) cover the AI policy, roles and a concern-reporting channel, an approved-AI-tools list, AI impact assessment, the AI inventory, data quality and provenance, AI security testing (prompt injection, data leakage), monitoring and logs, AI supplier terms, AI incident communication and user documentation. Each references the matching ISO/IEC 42001:2023 Annex A controls (A.2 to A.10). The Community Bank incident shows why the approved-AI-tools rule (AI-03) matters.

## How it works

```mermaid
flowchart LR
    C[controls.csv<br/>44 controls mapped to<br/>ISO 27001 · SOC 2 · NIST CSF · ISO 42001] --> V[Load + validate]
    I[incident_lessons.csv<br/>10 real breaches<br/>linked to controls] --> V
    R[risk_register.csv<br/>likelihood, impact,<br/>linked controls] --> V
    E[evidence.csv<br/>due and collected dates] --> V
    V --> S[Scoring<br/>inherent = L × I<br/>residual = inherent × 1 − 0.6 × control effectiveness]
    S --> D[HTML dashboard<br/>coverage · heat map · gaps ·<br/>breach exposure · overdue evidence]
    S --> G[control_gaps.csv]
```

### Scoring method

| Item | Rule |
|---|---|
| Inherent risk | likelihood (1–5) × impact (1–5) |
| Rating bands | Critical ≥ 15 · High ≥ 10 · Medium ≥ 5 · Low < 5 |
| Control effectiveness | Implemented = 1.0 · Partial = 0.5 · Not implemented = 0 |
| Residual risk | inherent × (1 − 0.6 × average effectiveness of linked controls). Controls can reduce a risk by at most 60%. |
| Framework coverage | weighted share of mapped controls that are implemented (Partial counts as half) |
| Breach exposure | Exposed if any linked control is Not implemented · Partly protected if any is Partial · otherwise Protected |

The input files are validated on load. Unknown statuses, out-of-range scores, duplicate IDs and risks linked to controls that don't exist are all rejected.

## Run it

```bash
pip install -r requirements.txt   # only pytest; the toolkit uses the standard library
python -m grc --as-of 2026-12-23  # writes reports/grc_dashboard.html and reports/control_gaps.csv
pytest -q                         # 10 unit tests
```

Example output:

```
Loaded 44 controls, 16 risks, 13 evidence items
  ISO/IEC 27001:2022 Annex A       coverage  56.1%
  SOC 2 Trust Services Criteria    coverage  59.7%
  NIST CSF 2.0                     coverage  56.4%
  ISO/IEC 42001:2023 Annex A (AI)  coverage  31.8%
  High or critical residual risks: 6
  Overdue evidence items: 3
  Real-world breaches we are exposed to: 8 of 10
```

To use your own data, replace the CSV files in `data/` (same columns) or point to another folder with `--data`.

## Notes

- The organisation, risks and evidence are **sample data** for demonstration. The breach summaries are written from the public reports linked in `incident_lessons.csv`; where a root cause has not been made public, the file says so.
- Control names are written in plain language. The framework references (Annex A numbers, TSC criteria, CSF subcategories) show **indicative** mappings and should be checked against the official standards before use in a real audit.
