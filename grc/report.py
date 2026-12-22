"""Builds the HTML compliance dashboard and a CSV gap report."""
from __future__ import annotations

import csv
import html
from datetime import date
from pathlib import Path

from grc.core import (control_gaps, framework_coverage, overdue_evidence, rating)
from grc.incidents import exposure, most_needed_controls, root_cause_summary

RATING_COLOUR = {"Critical": "#c62828", "High": "#ef6c00", "Medium": "#f9a825", "Low": "#2e7d32"}


def _e(v) -> str:
    return html.escape(str(v))


def heatmap(risks) -> str:
    cells = ""
    for impact in range(5, 0, -1):
        cells += f"<tr><th>{impact}</th>"
        for likelihood in range(1, 6):
            ids = [r.risk_id for r in risks if r.likelihood == likelihood and r.impact == impact]
            colour = RATING_COLOUR[rating(likelihood * impact)]
            cells += f'<td style="background:{colour}22;border-color:{colour}">{"<br>".join(ids)}</td>'
        cells += "</tr>"
    cells += "<tr><th></th>" + "".join(f"<th>{i}</th>" for i in range(1, 6)) + "</tr>"
    return f'<table class="heat"><caption>Impact (rows) x Likelihood (columns)</caption>{cells}</table>'


EXPOSURE_COLOUR = {"Exposed": "#c62828", "Partly protected": "#ef6c00", "Protected": "#2e7d32"}


def incident_section(controls, incidents) -> str:
    if not incidents:
        return ""
    rows = ""
    for i in incidents:
        ex = exposure(i, controls)
        rows += (f"<tr><td>{_e(i.disclosed)}</td><td>{_e(i.organisation)}<br><span class='muted'>{_e(i.sector)}</span></td>"
                 f"<td>{_e(i.what_happened)}</td><td>{_e(i.root_cause)}</td><td><b>{_e(i.solution_type)}</b><br>{_e(i.improvements)}</td>"
                 f"<td style='color:{EXPOSURE_COLOUR[ex['level']]}'><b>{ex['level']}</b><br>{_e(', '.join(ex['gaps']) or '-')}</td>"
                 f"<td><a href='{_e(i.source)}'>source</a></td></tr>")
    themes = "".join(f"<li>{_e(t)}: <b>{n}</b></li>" for t, n in root_cause_summary(incidents))
    needed = "".join(f"<li><b>{_e(c.control_id)}</b> {_e(c.control_name)} ({_e(c.status)}): would have helped in {n} incidents</li>"
                     for c, n in most_needed_controls(incidents, controls))
    exposed = sum(exposure(i, controls)["level"] == "Exposed" for i in incidents)
    return f"""<h2>Lessons from 2025-26 bank and IT-company breaches: could this happen to us?</h2>
<p>{len(incidents)} public incidents mapped to our controls. We are <b>exposed</b> to {exposed} of them today.</p>
<div style="display:flex;gap:40px"><div><b>Root-cause themes</b><ul>{themes}</ul></div>
<div><b>Top improvements to fund first</b><ol>{needed}</ol></div></div>
<table><tr><th>Disclosed</th><th>Organisation</th><th>What happened</th><th>Root cause</th><th>Solution type and improvements</th><th>Our exposure (gaps)</th><th>Source</th></tr>{rows}</table>"""


def build_dashboard(controls, risks, evidence, as_of: date, out_dir: Path, incidents=None) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    cov = framework_coverage(controls)
    overdue = overdue_evidence(evidence, as_of)
    gaps = control_gaps(controls, risks)

    cov_rows = "".join(
        f"<tr><td>{_e(name)}</td><td>{v['mapped_controls']}</td><td>{v['implemented']}</td>"
        f"<td>{v['partial']}</td><td>{v['not_implemented']}</td><td><b>{v['coverage_pct']}%</b></td></tr>"
        for name, v in cov.items())
    risk_rows = "".join(
        f"<tr><td>{_e(r.risk_id)}</td><td>{_e(r.title)}</td><td>{r.inherent_score}</td>"
        f"<td style='color:{RATING_COLOUR[rating(r.inherent_score)]}'><b>{rating(r.inherent_score)}</b></td>"
        f"<td>{r.residual_score}</td><td>{rating(r.residual_score)}</td><td>{_e(r.owner)}</td>"
        f"<td>{_e(r.treatment)}</td><td>{r.target_date}</td></tr>"
        for r in sorted(risks, key=lambda r: -r.residual_score))
    gap_rows = "".join(
        f"<tr><td>{_e(g['control'].control_id)}</td><td>{_e(g['control'].control_name)}</td>"
        f"<td>{_e(g['control'].status)}</td><td>{_e(g['control'].iso27001_2022)}</td>"
        f"<td>{_e(', '.join(g['open_risks']) or '-')}</td><td>{g['risk_exposure']}</td></tr>"
        for g in gaps)
    overdue_rows = "".join(
        f"<tr><td>{_e(e.evidence_id)}</td><td>{_e(e.control_id)}</td><td>{_e(e.description)}</td>"
        f"<td>{_e(e.owner)}</td><td>{e.due_date}</td><td>{(as_of - e.due_date).days}</td></tr>"
        for e in overdue) or "<tr><td colspan=6>No overdue evidence</td></tr>"

    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>GRC Compliance Dashboard</title>
<style>body{{font-family:Arial,sans-serif;margin:28px;color:#1b1b1b}}table{{border-collapse:collapse;margin:8px 0 26px;font-size:13px}}
th,td{{border:1px solid #ccc;padding:6px 9px;text-align:left;vertical-align:top}}th{{background:#eef3f9}}
.heat td{{width:70px;height:44px;text-align:center;font-size:12px}}.muted{{color:#666}}
.kpis{{display:flex;gap:14px;margin:12px 0 22px}}.kpi{{border:1px solid #ccc;border-radius:6px;padding:10px 16px}}
.kpi b{{display:block;font-size:22px}}</style></head><body>
<h1>GRC Compliance Dashboard</h1><p class="muted">As of {as_of} · sample organisation data</p>
<div class="kpis">
<div class="kpi"><b>{len(controls)}</b>controls</div>
<div class="kpi"><b>{sum(1 for r in risks if r.status == 'Open')}</b>open risks</div>
<div class="kpi"><b>{sum(1 for r in risks if rating(r.residual_score) in ('Critical', 'High'))}</b>high or critical residual risks</div>
<div class="kpi"><b>{len(overdue)}</b>overdue evidence items</div></div>
<h2>Framework coverage</h2><table><tr><th>Framework</th><th>Mapped</th><th>Implemented</th><th>Partial</th><th>Not implemented</th><th>Coverage</th></tr>{cov_rows}</table>
<h2>Risk heat map (inherent)</h2>{heatmap(risks)}
<h2>Risk register (sorted by residual risk)</h2><table><tr><th>ID</th><th>Risk</th><th>Inherent</th><th>Rating</th><th>Residual</th><th>Residual rating</th><th>Owner</th><th>Treatment</th><th>Target</th></tr>{risk_rows}</table>
<h2>Control gaps (ranked by open-risk exposure)</h2><table><tr><th>Control</th><th>Name</th><th>Status</th><th>ISO 27001</th><th>Open risks</th><th>Exposure</th></tr>{gap_rows}</table>
{incident_section(controls, incidents)}
<h2>Overdue audit evidence</h2><table><tr><th>Evidence</th><th>Control</th><th>Description</th><th>Owner</th><th>Due</th><th>Days overdue</th></tr>{overdue_rows}</table>
</body></html>"""
    out = out_dir / "grc_dashboard.html"
    out.write_text(page, encoding="utf-8")

    with open(out_dir / "control_gaps.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["control_id", "control_name", "status", "iso27001_2022", "soc2_tsc", "nist_csf_2",
                    "owner", "open_risks", "risk_exposure"])
        for g in gaps:
            c = g["control"]
            w.writerow([c.control_id, c.control_name, c.status, c.iso27001_2022, c.soc2_tsc,
                        c.nist_csf_2, c.owner, ";".join(g["open_risks"]), g["risk_exposure"]])
    return out
