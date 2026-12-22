"""Lessons from real 2025-26 bank and IT-company breaches, mapped to our controls.

For each incident we record what happened, the root cause, the type of solution
that would have helped and the concrete improvements, plus the controls in our
register that address it. We then answer the question a board asks after every
headline: "Could this happen to us?"
"""
from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from grc.core import Control, ValidationError


@dataclass
class Incident:
    incident_id: str
    organisation: str
    sector: str
    disclosed: str
    what_happened: str
    root_cause: str
    solution_type: str
    improvements: str
    linked_controls: list[str]
    source: str


def load_incidents(path: Path, controls: dict[str, Control]) -> list[Incident]:
    items = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            linked = [c for c in row["linked_controls"].split(";") if c]
            unknown = [c for c in linked if c not in controls]
            if unknown:
                raise ValidationError(f"{row['incident_id']}: unknown linked controls {unknown}")
            if not row["source"].startswith("https://"):
                raise ValidationError(f"{row['incident_id']}: every incident needs a public source link")
            items.append(Incident(**{**row, "linked_controls": linked}))
    return items


def exposure(incident: Incident, controls: dict[str, Control]) -> dict:
    """How exposed are we to the same failure? Based on the status of the linked controls."""
    statuses = [controls[c].status for c in incident.linked_controls]
    gaps = [c for c in incident.linked_controls if controls[c].status != "Implemented"]
    if "Not implemented" in statuses:
        level = "Exposed"
    elif "Partial" in statuses:
        level = "Partly protected"
    else:
        level = "Protected"
    return {"level": level, "gaps": gaps}


def root_cause_summary(incidents: list[Incident]) -> list[tuple[str, int]]:
    """Groups root causes into broad themes and counts them."""
    themes = Counter()
    for i in incidents:
        rc = i.root_cause.lower()
        if "social engineering" in rc:
            themes["Social engineering"] += 1
        elif "third-party" in rc or "vendor" in rc or "supply chain" in rc:
            themes["Third parties and vendors"] += 1
        elif "ai" in rc.split() or "ai tool" in rc:
            themes["AI misuse"] += 1
        elif "insider" in rc or "leaver" in rc:
            themes["Insiders and leavers"] += 1
        elif "change" in rc or "release" in rc:
            themes["Change and release failures"] += 1
        else:
            themes["Access control"] += 1
    return themes.most_common()


def most_needed_controls(incidents: list[Incident], controls: dict[str, Control], top: int = 5):
    """Controls that would have helped in the most incidents and are not yet fully in place."""
    counts = Counter(c for i in incidents for c in i.linked_controls if controls[c].status != "Implemented")
    return [(controls[c], n) for c, n in counts.most_common(top)]
