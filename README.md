# GRC Compliance Toolkit

A lightweight **Governance, Risk and Compliance** toolkit in Python. It takes a control register, a risk register and an audit-evidence tracker, and produces:

- **Framework coverage** for ISO/IEC 27001:2022 Annex A, SOC 2 Trust Services Criteria and NIST CSF 2.0, from one control set mapped to all three
- **Risk scoring** on a 5×5 likelihood × impact matrix: inherent risk, plus residual risk based on how well the linked controls are implemented
- **A risk heat map** and a register sorted by residual risk
- **Control gap analysis** that ranks unimplemented controls by how much open risk depends on them
- **Overdue audit evidence**, with days overdue and owner
- **An HTML dashboard** (`reports/grc_dashboard.html`) and a CSV gap report for remediation tracking

It shows the day-to-day work of a GRC analyst: control mapping, risk assessment, treatment tracking and audit readiness.

## How it works

```mermaid
flowchart LR
    C[controls.csv<br/>28 controls mapped to<br/>ISO 27001 · SOC 2 · NIST CSF] --> V[Load + validate]
    R[risk_register.csv<br/>likelihood, impact,<br/>linked controls] --> V
    E[evidence.csv<br/>due and collected dates] --> V
    V --> S[Scoring<br/>inherent = L × I<br/>residual = inherent × 1 − 0.6 × control effectiveness]
    S --> D[HTML dashboard<br/>coverage · heat map · gaps · overdue evidence]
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

The input files are validated on load. Unknown statuses, out-of-range scores, duplicate IDs and risks linked to controls that don't exist are all rejected.

## Run it

```bash
pip install -r requirements.txt   # only pytest; the toolkit uses the standard library
python -m grc --as-of 2026-12-22  # writes reports/grc_dashboard.html and reports/control_gaps.csv
pytest -q                         # 7 unit tests
```

Example output:

```
Loaded 28 controls, 11 risks, 13 evidence items
  ISO/IEC 27001:2022 Annex A       coverage  69.6%
  SOC 2 Trust Services Criteria    coverage  70.4%
  NIST CSF 2.0                     coverage  68.5%
  High or critical residual risks: 3
  Overdue evidence items: 3
```

To use your own data, replace the three CSV files in `data/` (same columns) or point to another folder with `--data`.

## Notes

- The organisation, risks and evidence are **sample data** for demonstration.
- Control names are written in plain language. The framework references (Annex A numbers, TSC criteria, CSF subcategories) show **indicative** mappings and should be checked against the official standards before use in a real audit.
