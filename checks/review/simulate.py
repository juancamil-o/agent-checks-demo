"""Code review: measure what each difference between the code and the rules changes.

A simulation runs the Python replica with a set of readings and compares the
result with the R output: who would qualify or not, who would get a seat or not.

1. Write down the readings the R code uses, as you understand them, in
   <review>/code_reading.yaml (only the values that differ from the catalog).
2. Check the reading: with it, the replica must reproduce the R output exactly.

       python -m checks.review.simulate --code selection --catalog catalog/call-2026.yaml \\
           --out <review> --id SIM-00 --title "Replica with the code's reading" --reading <review>/code_reading.yaml

3. Then change one value back to the rules at a time, to measure its effect:

       python -m checks.review.simulate ... --id SIM-01 --title "ELI-01 as written" \\
           --reading <review>/code_reading.yaml --set max_age=28

Values in --set are read as YAML: --set "resident_statuses=[resident]".
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import yaml

from ..common import md_table, write_json
from . import replica


def params_for(catalog: dict, reading: Path | None, sets: list[str]) -> tuple[dict, dict]:
    params = replica.catalog_params(catalog)
    changed = {}
    if reading:
        changed.update(yaml.safe_load(reading.read_text(encoding="utf-8")) or {})
    for item in sets:
        key, _, value = item.partition("=")
        changed[key.strip()] = yaml.safe_load(value)
    unknown = set(changed) - set(params)
    if unknown:
        raise SystemExit(f"Unknown readings: {', '.join(sorted(unknown))}. Known: {', '.join(sorted(params))}.")
    params.update(changed)
    return params, changed


PEOPLE_READINGS = {"exclude_ids"}  # readings that list applicants: the record keeps how many, not who


def recorded(changed: dict) -> dict:
    return {k: (f"{len(v)} applicant IDs written in the code" if k in PEOPLE_READINGS and v else v) for k, v in changed.items()}


def simulate(code_dir: Path, catalog_path: Path, reading: Path | None = None, sets: list[str] | None = None) -> tuple[dict, dict]:
    catalog = replica.load_catalog(catalog_path)
    params, changed = params_for(catalog, reading, sets or [])
    result = replica.run(replica.load_inputs(code_dir), params)
    changes = replica.compare(replica.from_outputs(replica.load_outputs(code_dir)), result)
    return {"readings": recorded(changed), "changes": replica.summarize(changes)}, changes


def sentence(summary: dict) -> str:
    c = summary["changes"]
    if not any(c[k] for k in ("qualify_gained", "qualify_lost", "seat_gained", "seat_lost", "rank_changed")):
        return "Reproduces the R output exactly: nobody changes."
    parts = []
    if c["qualify_gained"] or c["qualify_lost"]:
        parts.append(f"{c['qualify_gained']} more and {c['qualify_lost']} fewer qualify")
    if c["seat_gained"] or c["seat_lost"]:
        parts.append(f"{c['seat_gained']} gain a seat and {c['seat_lost']} lose one")
    if not parts:
        parts.append("nobody gains or loses a seat")
    parts.append(f"{c['rank_changed']} change place in the ranking")
    return "Against the R output: " + "; ".join(parts) + "."


def render(sims: list[dict]) -> str:
    lines = ["# Simulations", "", "Each one runs the replica with a set of readings and compares it with the R output. SIM-00 must show no change: it proves the reading of the code.", ""]
    rows = []
    for s in sims:
        c = s["changes"]
        readings = "; ".join(f"{k} = {json.dumps(v)}" for k, v in s["readings"].items()) or "the catalog"
        rows.append([s["id"], s["title"], readings, c["qualify_gained"], c["qualify_lost"], c["seat_gained"], c["seat_lost"], c["rank_changed"]])
    lines += [md_table(["ID", "What it simulates", "Readings", "Qualify +", "Qualify −", "Seat +", "Seat −", "Rank changes"], rows), ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--code", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="the review folder")
    parser.add_argument("--id", required=True, help="SIM-00, SIM-01…")
    parser.add_argument("--title", required=True)
    parser.add_argument("--reading", type=Path, help="YAML with the code's readings")
    parser.add_argument("--set", action="append", default=[], help="key=value on top of the reading")
    args = parser.parse_args()

    summary, changes = simulate(args.code, args.catalog, args.reading, args.set)
    entry = {"id": args.id, "title": args.title, **summary}
    path = args.out / "simulations.json"
    sims = [s for s in (json.loads(path.read_text(encoding="utf-8")) if path.exists() else []) if s["id"] != args.id]
    sims = sorted(sims + [entry], key=lambda s: s["id"])
    write_json(path, sims)
    (args.out / "simulations.md").write_text(render(sims), encoding="utf-8")

    rows = [{"applicant_id": a, "change": k} for k in ("qualify_gained", "qualify_lost", "seat_gained", "seat_lost") for a in changes[k]]
    (args.out / "detail").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["applicant_id", "change"]).to_csv(args.out / "detail" / f"{args.id}.csv", index=False)
    print(f"{args.id}  {args.title}. {sentence(summary)}")


if __name__ == "__main__":
    main()
