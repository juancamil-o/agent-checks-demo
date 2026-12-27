"""Code review, step 2: tests on the outputs of the selection code.

Each condition in the catalog becomes a query on what the R code produced. A
test counts people; it does not grade. Its status is "No cases" or "Has cases".
The people behind each test go to detail/, which never leaves this machine.

    python -m checks.review.output_tests --code selection --catalog catalog/call-2026.yaml \\
        --tests catalog/call-2026.tests.py --out output/code-review/<date>

A call's tests live next to its catalog and use the @output_test decorator.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from ..common import fmt, md_table, write_json
from . import replica

REGISTRY: list[dict] = []


@dataclass
class Result:
    people: list[str]  # applicant IDs with cases: they go to detail/, never to a report
    table: list[dict] | dict = field(default_factory=list)  # aggregates only
    note: str = ""


def output_test(test_id: str, rule: str, title: str):
    def wrap(fn):
        REGISTRY[:] = [t for t in REGISTRY if t["id"] != test_id]
        REGISTRY.append({"id": test_id, "rule": rule, "title": title, "fn": fn})
        return fn

    return wrap


class Context:
    """What a test can look at: the catalog, the R inputs and outputs, and the replica."""

    def __init__(self, code_dir: Path, catalog_path: Path):
        self.code_dir = Path(code_dir)
        self.catalog = replica.load_catalog(catalog_path)
        self.params = replica.catalog_params(self.catalog)
        self.inputs = replica.load_inputs(self.code_dir)
        self.outputs = replica.load_outputs(self.code_dir)
        self.people = self._people()

    def _people(self) -> pd.DataFrame:
        o = self.outputs
        p = o["eligibility"].copy()
        p["qualifies"] = p["qualifies"] == "TRUE"
        p["age_at_close"] = pd.to_numeric(p["age_at_close"])
        p["best_score"] = pd.to_numeric(p["best_score"])
        extra = self.inputs.applicants[["applicant_id", "id_type", "district", "program", "application_time"]]
        p = p.merge(extra, on="applicant_id", how="left")
        scores = o["scores"].drop(columns=["district"], errors="ignore")
        for c in ["income_group", "test_points", "income_points", "district_points", "total"]:
            scores[c] = pd.to_numeric(scores[c])
        p = p.merge(scores, on="applicant_id", how="left")
        ranking = o["ranking"][["applicant_id", "draw", "rank"]].copy()
        ranking["draw"] = pd.to_numeric(ranking["draw"])
        ranking["rank"] = pd.to_numeric(ranking["rank"])
        p = p.merge(ranking, on="applicant_id", how="left")
        p["seat"] = p["applicant_id"].isin(set(o["assignment"]["applicant_id"]))
        return p

    def rules_run(self) -> pd.DataFrame:
        """The replica with the rules as written in the catalog."""
        return replica.run(self.inputs, self.params)


def load_tests(path: Path) -> list[dict]:
    REGISTRY.clear()
    spec = importlib.util.spec_from_file_location("call_tests", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return list(REGISTRY)


def run_tests(code_dir: Path, catalog: Path, tests: Path, only: list[str] | None = None) -> tuple[list[dict], dict[str, list[str]]]:
    ctx = Context(code_dir, catalog)
    results, people = [], {}
    for t in load_tests(tests):
        if only and t["id"] not in only:
            continue
        r: Result = t["fn"](ctx)
        ids = sorted(set(r.people))
        people[t["id"]] = ids
        results.append({"id": t["id"], "rule": t["rule"], "title": t["title"], "status": "Has cases" if ids else "No cases", "people": len(ids), "table": r.table, "note": r.note})
    return results, people


def render(results: list[dict]) -> str:
    lines = ["# Tests on the outputs", "", "Each test counts people. It does not grade: «Has cases» says there is something to look at, not that something is wrong.", ""]
    lines += [md_table(["Test", "Rule", "What it counts", "Status", "People"], [[r["id"], r["rule"], r["title"], r["status"], fmt(r["people"])] for r in results]), ""]
    for r in results:
        lines += [f"## {r['id']} · {r['title']}", ""]
        if r["note"]:
            lines += [r["note"], ""]
        table = r["table"]
        if isinstance(table, dict) and table:
            lines += [md_table(["", "Value"], [[k, v] for k, v in table.items()]), ""]
        elif isinstance(table, list) and table:
            lines += [md_table(list(table[0].keys()), [list(row.values()) for row in table]), ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--code", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--tests", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", nargs="*", help="run only these test IDs and keep the others")
    args = parser.parse_args()

    # Run through the package module: it is the one the tests file registers into.
    from checks.review import output_tests as engine

    results, people = engine.run_tests(args.code, args.catalog, args.tests, args.only)
    out = args.out
    path = out / "tests.json"
    if args.only and path.exists():
        kept = [r for r in json.loads(path.read_text(encoding="utf-8")) if r["id"] not in args.only]
        results = kept + results
    write_json(path, results)
    (out / "tests.md").write_text(render(results), encoding="utf-8")
    detail = out / "detail"
    detail.mkdir(parents=True, exist_ok=True)
    for test_id, ids in people.items():
        pd.DataFrame({"applicant_id": ids}).to_csv(detail / f"{test_id}.csv", index=False)
    with_cases = [r for r in results if r["people"]]
    print(f"tests      {len(results)} run · {len(with_cases)} with cases · {out / 'tests.md'}")
    for r in with_cases:
        print(f"           {r['id']} ({r['rule']}): {fmt(r['people'])} people · {r['title']}")


if __name__ == "__main__":
    main()
