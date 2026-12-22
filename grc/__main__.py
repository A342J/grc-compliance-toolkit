"""Command line: python -m grc --as-of 2026-12-22 [--data data] [--out reports]"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from grc.core import (framework_coverage, load_controls, load_evidence, load_risks,
                      overdue_evidence, rating)
from grc.incidents import exposure, load_incidents
from grc.report import build_dashboard


def main() -> None:
    p = argparse.ArgumentParser(description="GRC compliance toolkit")
    p.add_argument("--data", default="data", help="folder with controls.csv, risk_register.csv, evidence.csv")
    p.add_argument("--out", default="reports", help="output folder")
    p.add_argument("--as-of", default=date.today().isoformat(), help="reporting date (YYYY-MM-DD)")
    args = p.parse_args()

    data, as_of = Path(args.data), date.fromisoformat(args.as_of)
    controls = load_controls(data / "controls.csv")
    risks = load_risks(data / "risk_register.csv", controls)
    evidence = load_evidence(data / "evidence.csv", controls)
    incidents_file = data / "incident_lessons.csv"
    incidents = load_incidents(incidents_file, controls) if incidents_file.exists() else []

    print(f"Loaded {len(controls)} controls, {len(risks)} risks, {len(evidence)} evidence items")
    for name, v in framework_coverage(controls).items():
        print(f"  {name:<32} coverage {v['coverage_pct']:>5}%")
    high = [r for r in risks if rating(r.residual_score) in ("Critical", "High")]
    print(f"  High or critical residual risks: {len(high)}")
    print(f"  Overdue evidence items: {len(overdue_evidence(evidence, as_of))}")
    if incidents:
        exposed = sum(exposure(i, controls)["level"] == "Exposed" for i in incidents)
        print(f"  Real-world breaches we are exposed to: {exposed} of {len(incidents)}")
    out = build_dashboard(controls, risks, evidence, as_of, Path(args.out), incidents)
    print(f"Dashboard: {out}")


if __name__ == "__main__":
    main()
