from datetime import date
from pathlib import Path

import pytest

from grc import core

DATA = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture
def registers():
    controls = core.load_controls(DATA / "controls.csv")
    risks = core.load_risks(DATA / "risk_register.csv", controls)
    evidence = core.load_evidence(DATA / "evidence.csv", controls)
    return controls, risks, evidence


def test_rating_bands():
    assert core.rating(25) == "Critical"
    assert core.rating(12) == "High"
    assert core.rating(6) == "Medium"
    assert core.rating(4) == "Low"


def test_residual_never_exceeds_inherent(registers):
    _, risks, _ = registers
    for r in risks:
        assert 0 < r.residual_score <= r.inherent_score


def test_fully_implemented_controls_cut_risk_by_60_percent(registers):
    controls, _, _ = registers
    risk = core.Risk("T-1", "test", "x", 5, 5, "o", "Mitigate", ["CTL-01"], date(2027, 1, 1), "Open")
    assert core.residual_score(risk, controls) == 10.0  # 25 * (1 - 0.6)


def test_coverage_is_a_percentage(registers):
    controls, _, _ = registers
    for v in core.framework_coverage(controls).values():
        assert 0 <= v["coverage_pct"] <= 100
        assert v["implemented"] + v["partial"] + v["not_implemented"] == v["mapped_controls"]


def test_overdue_evidence(registers):
    _, _, evidence = registers
    overdue = core.overdue_evidence(evidence, date(2026, 12, 22))
    assert [e.evidence_id for e in overdue] == ["EV-008", "EV-003", "EV-005"]


def test_unknown_linked_control_is_rejected(tmp_path, registers):
    controls, _, _ = registers
    bad = tmp_path / "risks.csv"
    bad.write_text("risk_id,title,category,likelihood,impact,owner,treatment,linked_controls,target_date,status\n"
                   "R-X,t,c,3,3,o,Mitigate,CTL-99,2027-01-01,Open\n")
    with pytest.raises(core.ValidationError):
        core.load_risks(bad, controls)


def test_gaps_exclude_implemented_controls(registers):
    controls, risks, _ = registers
    assert all(g["control"].status != "Implemented" for g in core.control_gaps(controls, risks))


def test_incidents_link_to_known_controls_and_have_sources(registers):
    from grc import incidents as inc
    controls, _, _ = registers
    items = inc.load_incidents(DATA / "incident_lessons.csv", controls)
    assert len(items) >= 10
    assert all(i.source.startswith("https://") for i in items)


def test_exposure_levels(registers):
    from grc import incidents as inc
    controls, _, _ = registers
    i = inc.Incident("T", "o", "s", "2026", "w", "r", "t", "imp", ["CTL-01"], "https://x")
    assert inc.exposure(i, controls)["level"] == "Protected"        # CTL-01 implemented
    i.linked_controls = ["CTL-01", "CTL-08"]                        # CTL-08 not implemented
    assert inc.exposure(i, controls) == {"level": "Exposed", "gaps": ["CTL-08"]}


def test_iso42001_is_a_reported_framework(registers):
    controls, _, _ = registers
    cov = core.framework_coverage(controls)
    assert cov["ISO/IEC 42001:2023 Annex A (AI)"]["mapped_controls"] == 11
