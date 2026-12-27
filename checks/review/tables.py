"""Code review: write the subagent's matrix and observations as CSV.

The subagent writes two JSON files in the review folder, each a list of objects:

- matrix.json: one object per catalog rule, with the columns of matrix.csv;
- observations.json: one object per observation, with the columns of
  observations.csv except the decision columns, which belong to the team.

This script checks the keys and writes the CSV files with fixed columns, so no
CSV is written by hand. A list becomes text joined with « · », as in locations.
The decision columns are written empty.

    python -m checks.review.tables --review <review>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ..common import write_csv
from .verify import DECISION_COLUMNS, MATRIX_COLUMNS, OBS_COLUMNS

OPTIONAL = {"history"}  # empty on a first review
TABLES = {"matrix": MATRIX_COLUMNS, "observations": OBS_COLUMNS}


def text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return " · ".join(text(v) for v in value)
    return str(value).strip()


def convert(review: Path, name: str) -> tuple[int, list[str]]:
    columns = TABLES[name]
    required = [c for c in columns if c not in DECISION_COLUMNS and c not in OPTIONAL]
    source = review / f"{name}.json"
    if not source.exists():
        return 0, [f"{source.name} is missing."]
    try:
        rows = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        return 0, [f"{source.name} is not valid JSON: {error}."]
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        return 0, [f"{source.name} must be a list of objects."]
    problems = []
    for i, row in enumerate(rows, 1):
        label = row.get("id") or row.get("rule_id") or f"object {i}"
        missing = [c for c in required if c not in row]
        unknown = [k for k in row if k not in columns]
        filled = [c for c in DECISION_COLUMNS if text(row.get(c))]
        if missing:
            problems.append(f"{label}: missing {', '.join(missing)}.")
        if unknown:
            problems.append(f"{label}: unknown keys {', '.join(unknown)}. The columns are: {', '.join(columns)}.")
        if filled:
            problems.append(f"{label}: {', '.join(filled)} must stay empty; the team fills them.")
    if problems:
        return 0, problems
    write_csv(review / f"{name}.csv", [{c: text(r.get(c)) for c in columns} for r in rows], columns)
    return len(rows), []


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--review", type=Path, required=True)
    args = parser.parse_args()
    failed = False
    for name in TABLES:
        count, problems = convert(args.review, name)
        if problems:
            failed = True
            print(f"{name}.csv not written:")
            print("\n".join(f"  - {p}" for p in problems))
        else:
            print(f"{name}.csv  {count} rows")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
