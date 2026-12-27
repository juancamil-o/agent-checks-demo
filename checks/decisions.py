"""The decision sheet: the only file where a person closes an alert.

The scripts add new alerts and refresh their text, but they never write in the
decision columns. An alert that stops showing up keeps its row and its decision.
"""

from __future__ import annotations

from pathlib import Path

from .common import read_csv, write_csv

DECISION_COLUMNS = ["decision", "reason", "decided_by", "decided_on"]
COLUMNS = ["alert_id", "level", "check", "finding", "people"] + DECISION_COLUMNS
GONE = "[no longer found] "


def update(path: Path, alerts: list[dict]) -> list[dict]:
    """alerts: dicts with alert_id, level, check, finding and people."""
    previous = {row["alert_id"]: row for row in read_csv(path)}
    rows = []
    for alert in alerts:
        row = {c: alert.get(c, "") for c in COLUMNS[:5]}
        kept = previous.pop(alert["alert_id"], {})
        for c in DECISION_COLUMNS:
            row[c] = kept.get(c, "")
        rows.append(row)
    for row in previous.values():
        if any(row.get(c) for c in DECISION_COLUMNS):
            row["finding"] = GONE + row["finding"].removeprefix(GONE)
            rows.append(row)
    write_csv(path, rows, COLUMNS)
    return rows


def undecided(rows: list[dict]) -> list[dict]:
    return [r for r in rows if not r.get("decision") and not r["finding"].startswith(GONE)]
