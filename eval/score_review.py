"""Scores a code review against the answer key of planted issues.

An observation finds a planted issue when it cites the same rule (any rule,
for an issue that breaks none) and the same script, with lines that overlap the
planted ones, give or take 1. Its effect is right when it is one the key accepts. Observations that match nothing planted are listed as
extra: they are not wrong by definition, but someone should read them.

    python eval/score_review.py output/code-review/<date>
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import yaml

KEY = Path(__file__).resolve().parent / "planted_code_issues.yaml"
LOCATION = re.compile(r"([\w./-]+\.R):(\d+)(?:-(\d+))?")


def spans(location: str) -> list[tuple[str, int, int]]:
    return [(m.group(1).split("/")[-1], int(m.group(2)), int(m.group(3) or m.group(2))) for m in LOCATION.finditer(location)]


def hits(observation: dict, issue: dict, slack: int = 1) -> bool:
    if issue["rule"] not in ("", "—") and observation.get("rule") != issue["rule"]:
        return False
    lo, hi = issue["lines"][0] - slack, issue["lines"][1] + slack
    return any(f == issue["file"] and a <= hi and b >= lo for f, a, b in spans(observation.get("location", "")))


def score(observations: list[dict], key: dict) -> dict:
    rows, used = [], set()
    for issue in key["planted"]:
        found = [o for o in observations if hits(o, issue)]
        used.update(o["id"] for o in found)
        rows.append({
            "issue": issue["key"],
            "rule": issue["rule"],
            "what": issue["what"],
            "found_by": ", ".join(o["id"] for o in found),
            "effect_right": any(o.get("effect") in issue["effects"] for o in found),
            "effects_given": ", ".join(sorted({o.get("effect", "") for o in found})),
        })
    extra = [o for o in observations if o["id"] not in used]
    return {"rows": rows, "found": sum(1 for r in rows if r["found_by"]), "planted": len(rows), "effect_right": sum(r["effect_right"] for r in rows), "extra": extra}


def render(s: dict) -> str:
    lines = [
        "# Score of the code review against the planted issues",
        "",
        f"**Found {s['found']} of {s['planted']} planted issues.** The effect category is right in {s['effect_right']} of them. {len(s['extra'])} observations match nothing planted.",
        "",
        "| Planted issue | Rule | Found by | Effect given | Effect right |",
        "|---|---|---|---|---|",
    ]
    for r in s["rows"]:
        lines.append(f"| {r['what']} | {r['rule']} | {r['found_by'] or 'not found'} | {r['effects_given'] or '–'} | {'yes' if r['effect_right'] else 'no'} |")
    if s["extra"]:
        lines += ["", "## Observations that match nothing planted", "", "Not wrong by definition: a person should read them.", ""]
        lines += [f"- {o['id']} · {o.get('effect', '')} · {o.get('location', '')} · {o.get('why_flagged', '')}" for o in s["extra"]]
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    review = Path(sys.argv[1])
    with open(review / "observations.csv", encoding="utf-8-sig", newline="") as handle:
        observations = list(csv.DictReader(handle))
    s = score(observations, yaml.safe_load(KEY.read_text(encoding="utf-8")))
    (review / "score.md").write_text(render(s), encoding="utf-8")
    print(render(s))


if __name__ == "__main__":
    main()
