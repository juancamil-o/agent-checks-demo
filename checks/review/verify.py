"""Code review: check the subagent's work before anything goes to the team.

The orchestrator runs this after the code-reviewer subagent. It does not judge
the reading; it checks that the reading can be trusted to the letter:

- the matrix has one row per catalog rule, in order;
- every location exists in the code;
- every cited test or simulation exists;
- every number in an effect comes from a cited test or simulation;
- the simulation that proves the reading (SIM-00) reproduces the R output;
- the text describes and counts, without grading;
- nothing the team reads names a person: no applicant ID, ID number or birth date;
- the decision columns are empty, because they belong to the team.

    python -m checks.review.verify --review <review> --catalog catalog/call-2026.yaml --code selection
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from ..common import personal_data_in, personal_values, plural, read_csv
from . import replica

EFFECTS = ["Changes who gets a seat", "Changes who qualifies", "No effect on the list", "Reproducibility", "Missing information", "Clarity"]
READINGS = ["No observations", "With observations", "Not verifiable"]
TYPES = ["Rule", "No rule"]
MATRIX_COLUMNS = ["rule_id", "stage", "rule", "section", "location", "what_the_code_does", "tests", "agent_reading", "observations"]
OBS_COLUMNS = [
    "id", "rule", "type", "location", "what_the_code_does", "what_the_rules_say", "why_flagged",
    "effect", "effect_detail", "tests", "proposal", "history",
    "decision", "reason", "priority", "decided_on", "fixed_in_version",
]
DECISION_COLUMNS = ["decision", "reason", "priority", "decided_on", "fixed_in_version"]
GRADING = re.compile(r"\b(critical|severe|serious|major|minor|non-?compliant|violat\w*|incorrect|wrong|bad|poor)\b", re.I)
EVIDENCE = re.compile(r"\b(?:T-[A-Z]{3}-\d{2}|SIM-\d{2})\b")
LOCATION = re.compile(r"^([\w./-]+\.R):(\d+)(?:-(\d+))?$")


def numbers_in(value) -> set[int]:
    if isinstance(value, bool):
        return set()
    if isinstance(value, (int, float)):
        return {int(value)} if float(value).is_integer() else set()
    if isinstance(value, str):
        return {int(x) for x in re.findall(r"\d+", value)}
    if isinstance(value, dict):
        return set().union(*(numbers_in(v) for v in value.values()), *(numbers_in(k) for k in value)) if value else set()
    if isinstance(value, list):
        return set().union(*(numbers_in(v) for v in value)) if value else set()
    return set()


def cited_numbers(text: str) -> set[int]:
    """Numbers in a sentence, leaving out IDs, sections, line numbers and dates."""
    text = re.sub(r"\b(?:T-[A-Z]{3}-\d{2}|SIM-\d{2}|OBS-\d{2}|[A-Z]{3}-\d{2})\b", " ", text)
    text = re.sub(r"[\w./-]+\.R:\d+(?:-\d+)?", " ", text)
    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", text)
    text = re.sub(r"§?\b\d+\.\d+\b", " ", text)
    return {int(x) for x in re.findall(r"\b\d+\b", text)}


def verify(review: Path, catalog_path: Path, code_dir: Path) -> list[tuple[str, list[str]]]:
    catalog = replica.load_catalog(catalog_path)
    rule_ids = [r["id"] for r in catalog["rules"]]
    matrix = read_csv(review / "matrix.csv")
    obs = read_csv(review / "observations.csv")
    tests = json.loads((review / "tests.json").read_text(encoding="utf-8")) if (review / "tests.json").exists() else []
    sims = json.loads((review / "simulations.json").read_text(encoding="utf-8")) if (review / "simulations.json").exists() else []
    evidence = {t["id"]: t for t in tests} | {s["id"]: s for s in sims}
    obs_ids = [o.get("id", "") for o in obs]
    checks: list[tuple[str, list[str]]] = []

    # The matrix
    problems = []
    if not matrix:
        problems.append("matrix.csv is missing or empty.")
    else:
        missing_cols = [c for c in MATRIX_COLUMNS if c not in matrix[0]]
        if missing_cols:
            problems.append(f"matrix.csv lacks columns: {', '.join(missing_cols)}.")
        if [m.get("rule_id") for m in matrix] != rule_ids:
            problems.append("matrix.csv must have one row per catalog rule, in the catalog's order.")
        for m in matrix:
            if m.get("agent_reading") not in READINGS:
                problems.append(f"{m.get('rule_id')}: agent_reading must be one of {', '.join(READINGS)}.")
            if m.get("agent_reading") == "With observations":
                for ref in re.findall(r"OBS-\d{2}", m.get("observations", "")) or ["(none)"]:
                    if ref not in obs_ids:
                        problems.append(f"{m.get('rule_id')}: cites {ref}, which is not in observations.csv.")
            if m.get("agent_reading") == "Not verifiable" and not m.get("observations"):
                problems.append(f"{m.get('rule_id')}: «Not verifiable» needs the reason in observations.")
    checks.append(("One matrix row per catalog rule", problems))

    # The observations sheet
    problems = []
    if not obs:
        problems.append("observations.csv is missing or empty.")
    else:
        missing_cols = [c for c in OBS_COLUMNS if c not in obs[0]]
        if missing_cols:
            problems.append(f"observations.csv lacks columns: {', '.join(missing_cols)}.")
        if obs_ids != [f"OBS-{i:02d}" for i in range(1, len(obs) + 1)]:
            problems.append("IDs must run OBS-01, OBS-02… with no gaps.")
        order = [EFFECTS.index(o["effect"]) for o in obs if o.get("effect") in EFFECTS]
        if order != sorted(order):
            problems.append("Observations must be sorted by effect, «Changes who gets a seat» first.")
        for o in obs:
            if o.get("effect") not in EFFECTS:
                problems.append(f"{o.get('id')}: effect must be one of {', '.join(EFFECTS)}.")
            if o.get("type") not in TYPES:
                problems.append(f"{o.get('id')}: type must be «Rule» or «No rule».")
            if o.get("type") == "Rule" and o.get("rule") not in rule_ids:
                problems.append(f"{o.get('id')}: rule {o.get('rule')} is not in the catalog.")
    checks.append(("Observations are complete and in order", problems))

    # Locations
    problems = []
    for o in obs:
        for part in [p.strip() for p in o.get("location", "").split("·") if p.strip()] or ["(none)"]:
            m = LOCATION.match(part)
            if not m:
                problems.append(f"{o.get('id')}: location «{part}» is not script.R:start-end.")
                continue
            path = code_dir / m.group(1)
            start, end = int(m.group(2)), int(m.group(3) or m.group(2))
            if not path.exists():
                problems.append(f"{o.get('id')}: {m.group(1)} does not exist.")
            elif not 1 <= start <= end <= len(path.read_text(encoding="utf-8").splitlines()):
                problems.append(f"{o.get('id')}: lines {start}-{end} are outside {m.group(1)}.")
    checks.append(("Every location exists in the code", problems))

    # Evidence and numbers
    problems = []
    for o in obs:
        cited = set(EVIDENCE.findall(o.get("tests", "") + " " + o.get("effect_detail", "")))
        for ref in sorted(cited - set(evidence)):
            problems.append(f"{o.get('id')}: cites {ref}, which is not in tests.json or simulations.json.")
        allowed = set().union(*(numbers_in(evidence[r]) for r in cited if r in evidence)) if cited else set()
        stray = cited_numbers(o.get("effect_detail", "")) - allowed
        if stray:
            problems.append(f"{o.get('id')}: effect_detail has numbers that no cited test or simulation gives: {', '.join(str(n) for n in sorted(stray))}.")
        if o.get("effect") in EFFECTS[:3] and not cited:
            problems.append(f"{o.get('id')}: an effect on the list needs a test or simulation that measures it.")
    sim00 = evidence.get("SIM-00")
    if any(o.get("effect") in EFFECTS[:2] for o in obs):
        if not sim00:
            problems.append("SIM-00 is missing: the reading of the code has not been proven against the R output.")
        elif any(sim00["changes"][k] for k in ("qualify_gained", "qualify_lost", "seat_gained", "seat_lost", "rank_changed")):
            problems.append("SIM-00 does not reproduce the R output, so the effects measured from it cannot be trusted.")
    checks.append(("Every number comes from a test or simulation", problems))

    # Wording
    problems = []
    for o in obs:
        for col in ("what_the_code_does", "why_flagged", "effect_detail", "proposal"):
            for word in GRADING.findall(o.get(col, "")):
                problems.append(f"{o.get('id')}: «{word}» in {col} grades instead of describing.")
    questions = review / "questions.md"
    if not questions.exists():
        problems.append("questions.md is missing.")
    checks.append(("Describes and counts, without grading", problems))

    # Data about people: what the team reads says how many, never who
    personal = personal_values([code_dir / "input" / "applicants.csv"])
    problems = []
    for name in ("matrix.csv", "observations.csv", "questions.md"):
        path = review / name
        named = personal_data_in(path.read_text(encoding="utf-8-sig"), personal) if path.exists() else 0
        if named:
            problems.append(f"{name} names people: {plural(named, 'value', 'values')} from the applicant list. Say how many, not who.")
    checks.append(("No data about people", problems))

    # Decisions belong to the team
    problems = [f"{o.get('id')}: {c} must be empty; it belongs to the team." for o in obs for c in DECISION_COLUMNS if o.get(c)]
    checks.append(("The decision columns are empty", problems))
    return checks


def render(checks: list[tuple[str, list[str]]]) -> str:
    lines = ["# Verification of the code reading", ""]
    lines += [f"- {'OK' if not p else 'NO'} · {name}" for name, p in checks]
    for name, problems in checks:
        if problems:
            lines += ["", f"## {name}", ""] + [f"- {p}" for p in problems]
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--code", type=Path, required=True)
    args = parser.parse_args()
    checks = verify(args.review, args.catalog, args.code)
    (args.review / "verification.md").write_text(render(checks), encoding="utf-8")
    failed = [name for name, p in checks if p]
    print(render(checks))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
