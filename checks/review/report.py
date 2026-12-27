"""Code review: the package the team decides on, and the final report once it has.

    python -m checks.review.report --review <review> --catalog catalog/call-2026.yaml

While any observation waits for a decision, send/ holds the email that asks for
decisions, the observations sheet with empty decision columns, the report to
decide on and the matrix. Each person's answers are saved as they arrive (CSV or
Excel) in <review>/responses/, never edited. The script joins them by
observation ID and marks «Conflict» when two people decide differently.

When every observation is decided, send/ holds the final report: the findings
the team confirmed and, in an annex, what it set aside and why.
"""

from __future__ import annotations

import argparse
import json
import shutil
from collections import Counter
from pathlib import Path

from ..common import md_table, plural, read_csv, read_table, write_csv
from . import replica
from .verify import DECISION_COLUMNS, EFFECTS, OBS_COLUMNS, READINGS

VALID = {"finding": "Finding", "not a finding": "Not a finding"}


def load_responses(folder: Path) -> dict[str, dict[str, dict]]:
    """Each file is one person's answers, named after them. Unknown files are ignored."""
    out = {}
    for path in sorted(folder.glob("*")) if folder.exists() else []:
        if path.suffix.lower() == ".csv":
            rows = read_csv(path)
        elif path.suffix.lower() == ".xlsx":
            rows = read_table(path).to_dict("records")
        else:
            continue
        out[path.stem] = {r["id"]: r for r in rows if r.get("id")}
    return out


def merge(observations: list[dict], responses: dict[str, dict[str, dict]]) -> list[dict]:
    merged = []
    for o in observations:
        answers, unknown = [], []
        for who, rows in responses.items():
            raw = (rows.get(o["id"], {}).get("decision") or "").strip()
            if not raw:
                continue
            value = VALID.get(raw.lower())
            if value is None:
                unknown.append(f"{who} wrote «{raw}»")
                continue
            r = rows[o["id"]]
            answers.append({"who": who, "decision": value, **{c: (r.get(c) or "").strip() for c in DECISION_COLUMNS[1:]}})
        kinds = {a["decision"] for a in answers}
        status = "Pending" if not answers else ("Conflict" if len(kinds) > 1 else "Decided")
        merged.append({**o, "status": status, "decision": answers[0]["decision"] if status == "Decided" else "", "answers": answers, "unknown": unknown})
    return merged


def team_line(m: dict) -> str:
    if m["status"] == "Pending":
        return "waiting for a decision"
    who = "; ".join(f"{a['who']}: {a['decision']}" + (f" ({a['reason']})" if a["reason"] else "") for a in m["answers"])
    return f"{m['status'].lower()}: {who}"


def observation_block(m: dict, sections: dict) -> list[str]:
    rule = m["rule"] if m["rule"] not in ("", "—") else "no rule"
    section = f" (§{sections[m['rule']]})" if m["rule"] in sections else ""
    lines = [
        f"### {m['id']} · {m['effect']} · {rule}{section}",
        "",
        f"- **Where:** {m['location']}",
        f"- **What the code does:** {m['what_the_code_does']}",
        f"- **What the rules say:** {m['what_the_rules_say']}",
        f"- **Why it is flagged:** {m['why_flagged']}",
        f"- **Effect:** {m['effect_detail']}",
        f"- **Agent's proposal:** {m['proposal']}",
    ]
    if m.get("history"):
        lines.append(f"- **Earlier reviews:** {m['history']}")
    lines.append(f"- **Team:** {team_line(m)}")
    if m["unknown"]:
        lines.append(f"- **Answers not understood:** {'; '.join(m['unknown'])}. Use «Finding» or «Not a finding».")
    lines.append("")
    return lines


def build(review: Path, catalog_path: Path) -> dict:
    catalog = replica.load_catalog(catalog_path)
    sections = {r["id"]: r["section"] for r in catalog["rules"]}
    observations = read_csv(review / "observations.csv")
    matrix = read_csv(review / "matrix.csv")
    version = json.loads((review / "inventory.json").read_text(encoding="utf-8"))["version"] if (review / "inventory.json").exists() else "unknown"
    merged = merge(observations, load_responses(review / "responses"))
    status = Counter(m["status"] for m in merged)
    by_effect = Counter(m["effect"] for m in merged)
    readings = Counter(m.get("agent_reading") for m in matrix)
    email = catalog.get("email", {})
    call = catalog["call"]
    done = bool(merged) and status["Decided"] == len(merged)

    write_csv(
        review / "decisions.csv",
        [{"id": m["id"], "effect": m["effect"], "status": m["status"], "decision": m["decision"], "answers": " | ".join(f"{a['who']}: {a['decision']}" for a in m["answers"])} for m in merged],
        ["id", "effect", "status", "decision", "answers"],
    )

    send = review / "send"
    if send.exists():
        shutil.rmtree(send)
    send.mkdir(parents=True)
    header = [f"**To:** {', '.join(email.get('to', []))}  ", f"**Cc:** {', '.join(email.get('cc', []))}  "]
    phrases = {"No observations": "without observations", "With observations": "with observations", "Not verifiable": "not verifiable"}
    summary_rules = f"{len(matrix)} rules: " + ", ".join(f"{readings[r]} {phrases[r]}" for r in READINGS if readings[r])
    summary_obs = plural(len(merged), "observation", "observations") + ": " + ", ".join(f"{by_effect[e]} «{e.lower()}»" for e in EFFECTS if by_effect[e])

    if not done:
        sheet = f"observations_{call}_{version}.csv"
        write_csv(send / sheet, [{c: ("" if c in DECISION_COLUMNS else o.get(c, "")) for c in OBS_COLUMNS} for o in observations], OBS_COLUMNS)
        if (review / "matrix.csv").exists():
            shutil.copy(review / "matrix.csv", send / "matrix.csv")
        waiting = [m for m in merged if m["status"] != "Decided"]
        lines = [f"# Code review · {call} · code version `{version}` · to decide", ""]
        lines += [f"**Status:** {plural(len(merged), 'observation', 'observations')} · {status['Decided']} decided · {status['Conflict']} in conflict · {status['Pending']} waiting", ""]
        lines += ["The agent does not decide what is a finding. Each observation says what the code does, what the rules say and what it changes, measured. The team decides.", ""]
        lines += ["## By effect", "", md_table(["Effect", "Observations"], [[e, by_effect[e]] for e in EFFECTS if by_effect[e]]), ""]
        lines += ["## Observations", ""]
        for m in merged:
            lines += observation_block(m, sections)
        lines += ["## Rules", "", summary_rules + ". The full matrix is in matrix.csv.", ""]
        if (review / "questions.md").exists():
            lines += ["## Questions for the team", "", (review / "questions.md").read_text(encoding="utf-8").strip(), ""]
        (send / "report.md").write_text("\n".join(lines), encoding="utf-8")

        mail = header + [f"**Subject:** Code review of {call} (version {version}): {plural(len(waiting), 'observation', 'observations')} to decide", "", "Hello team,", ""]
        mail += [f"We reviewed version {version} of the selection code against the rules catalog (a draft) and the rules document.", ""]
        mail += [f"- {summary_rules}.", f"- {summary_obs}.", ""]
        if status["Decided"] or status["Conflict"]:
            mail += [f"{plural(status['Decided'], 'observation is', 'observations are')} decided. Please decide what is left ({plural(len(waiting), 'observation', 'observations')}) in the attached sheet: «Finding» or «Not a finding», with a reason, and keep the file name with your name.", ""]
        else:
            mail += ["Please write your decision for each observation in the attached sheet: «Finding» or «Not a finding», with a reason, and keep the file name with your name. The agent does not decide; it describes and measures.", ""]
        conflicts = [m for m in merged if m["status"] == "Conflict"]
        if conflicts:
            mail += ["**In conflict** (two people decided differently):", ""] + [f"- {m['id']}: {team_line(m)}" for m in conflicts] + [""]
        mail += [f"Attached: report.md, {sheet} and matrix.csv. The people behind each count are not attached.", "", email.get("signature", ""), ""]
        (send / "email.md").write_text("\n".join(mail), encoding="utf-8")
    else:
        confirmed = [m for m in merged if m["decision"] == "Finding"]
        set_aside = [m for m in merged if m["decision"] == "Not a finding"]
        lines = [f"# Code review · {call} · code version `{version}` · final report", ""]
        lines += [f"The team decided all {plural(len(merged), 'observation', 'observations')}: {len(confirmed)} confirmed as findings and {len(set_aside)} set aside.", ""]
        lines += ["## Confirmed findings", ""]
        for m in confirmed:
            lines += observation_block(m, sections)
        lines += ["## Annex · set aside, and why", ""]
        lines += [md_table(["ID", "Effect", "Rule", "Reason"], [[m["id"], m["effect"], m["rule"], "; ".join(a["reason"] for a in m["answers"] if a["reason"]) or "–"] for m in set_aside]) if set_aside else "Nothing was set aside.", ""]
        (send / "final_report.md").write_text("\n".join(lines), encoding="utf-8")
        mail = header + [f"**Subject:** Code review of {call} (version {version}): final report", "", "Hello team,", ""]
        mail += [f"Every observation has a decision. {len(confirmed)} are findings; the report lists them, and its annex keeps what was set aside and why.", ""]
        mail += ["The next version of the code gets a new review, which looks again at each confirmed finding.", "", email.get("signature", ""), ""]
        (send / "email.md").write_text("\n".join(mail), encoding="utf-8")
    return {"version": version, "status": dict(status), "done": done}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    args = parser.parse_args()
    out = build(args.review, args.catalog)
    s = out["status"]
    state = "final report ready" if out["done"] else f"{s.get('Decided', 0)} decided, {s.get('Conflict', 0)} in conflict, {s.get('Pending', 0)} waiting"
    print(f"package    code version {out['version']} · {state} · {args.review / 'send'}")


if __name__ == "__main__":
    main()
