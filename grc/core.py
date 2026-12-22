"""Core GRC logic: load and validate registers, score risks, measure framework coverage,
find overdue evidence and control gaps.

Only the Python standard library is used, so the toolkit runs anywhere.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

STATUS_WEIGHT = {"Implemented": 1.0, "Partial": 0.5, "Not implemented": 0.0}
FRAMEWORKS = {"iso27001_2022": "ISO/IEC 27001:2022 Annex A",
              "soc2_tsc": "SOC 2 Trust Services Criteria",
              "nist_csf_2": "NIST CSF 2.0",
              "iso42001_2023": "ISO/IEC 42001:2023 Annex A (AI)"}


class ValidationError(ValueError):
    """Raised when an input register breaks a rule."""


@dataclass
class Control:
    control_id: str
    domain: str
    control_name: str
    iso27001_2022: str
    soc2_tsc: str
    nist_csf_2: str
    iso42001_2023: str
    owner: str
    status: str

    @property
    def effectiveness(self) -> float:
        return STATUS_WEIGHT[self.status]


@dataclass
class Risk:
    risk_id: str
    title: str
    category: str
    likelihood: int
    impact: int
    owner: str
    treatment: str
    linked_controls: list[str]
    target_date: date
    status: str
    residual_score: float = field(default=0.0)

    @property
    def inherent_score(self) -> int:
        return self.likelihood * self.impact


@dataclass
class Evidence:
    evidence_id: str
    control_id: str
    description: str
    owner: str
    due_date: date
    collected_date: date | None
    status: str


def rating(score: float) -> str:
    """Rating bands for a 5x5 matrix."""
    if score >= 15:
        return "Critical"
    if score >= 10:
        return "High"
    if score >= 5:
        return "Medium"
    return "Low"


def _read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_controls(path: Path) -> dict[str, Control]:
    controls: dict[str, Control] = {}
    for row in _read(path):
        c = Control(**row)
        if c.status not in STATUS_WEIGHT:
            raise ValidationError(f"{c.control_id}: unknown status '{c.status}'")
        if c.control_id in controls:
            raise ValidationError(f"Duplicate control id {c.control_id}")
        controls[c.control_id] = c
    return controls


def load_risks(path: Path, controls: dict[str, Control]) -> list[Risk]:
    risks = []
    for row in _read(path):
        likelihood, impact = int(row["likelihood"]), int(row["impact"])
        if not (1 <= likelihood <= 5 and 1 <= impact <= 5):
            raise ValidationError(f"{row['risk_id']}: likelihood and impact must be 1 to 5")
        linked = [c for c in row["linked_controls"].split(";") if c]
        unknown = [c for c in linked if c not in controls]
        if unknown:
            raise ValidationError(f"{row['risk_id']}: unknown linked controls {unknown}")
        risks.append(Risk(row["risk_id"], row["title"], row["category"], likelihood, impact,
                          row["owner"], row["treatment"], linked,
                          date.fromisoformat(row["target_date"]), row["status"]))
    for r in risks:
        r.residual_score = residual_score(r, controls)
    return risks


def load_evidence(path: Path, controls: dict[str, Control]) -> list[Evidence]:
    items = []
    for row in _read(path):
        if row["control_id"] not in controls:
            raise ValidationError(f"{row['evidence_id']}: unknown control {row['control_id']}")
        collected = date.fromisoformat(row["collected_date"]) if row["collected_date"] else None
        items.append(Evidence(row["evidence_id"], row["control_id"], row["description"], row["owner"],
                              date.fromisoformat(row["due_date"]), collected, row["status"]))
    return items


def residual_score(risk: Risk, controls: dict[str, Control], max_reduction: float = 0.6) -> float:
    """Residual risk = inherent score reduced by the average effectiveness of linked controls.

    Controls can cut a risk by at most 60 percent: some risk always remains.
    """
    if not risk.linked_controls:
        return float(risk.inherent_score)
    avg = sum(controls[c].effectiveness for c in risk.linked_controls) / len(risk.linked_controls)
    return round(risk.inherent_score * (1 - max_reduction * avg), 1)


def framework_coverage(controls: dict[str, Control]) -> dict[str, dict]:
    """Weighted implementation percentage per framework (Partial counts as half)."""
    out = {}
    for key, name in FRAMEWORKS.items():
        mapped = [c for c in controls.values() if getattr(c, key)]
        score = sum(c.effectiveness for c in mapped)
        out[name] = {"mapped_controls": len(mapped),
                     "implemented": sum(c.status == "Implemented" for c in mapped),
                     "partial": sum(c.status == "Partial" for c in mapped),
                     "not_implemented": sum(c.status == "Not implemented" for c in mapped),
                     "coverage_pct": round(100 * score / len(mapped), 1) if mapped else 0.0}
    return out


def overdue_evidence(evidence: list[Evidence], as_of: date) -> list[Evidence]:
    return sorted((e for e in evidence if e.collected_date is None and e.due_date < as_of),
                  key=lambda e: e.due_date)


def control_gaps(controls: dict[str, Control], risks: list[Risk]) -> list[dict]:
    """Controls that are not fully implemented, ranked by how much open risk depends on them."""
    gaps = []
    for c in controls.values():
        if c.status == "Implemented":
            continue
        dependent = [r for r in risks if c.control_id in r.linked_controls and r.status == "Open"]
        gaps.append({"control": c, "open_risks": [r.risk_id for r in dependent],
                     "risk_exposure": sum(r.inherent_score for r in dependent)})
    return sorted(gaps, key=lambda g: (-g["risk_exposure"], g["control"].control_id))
