"""The rules of the call, run in Python.

`run(inputs, params)` applies the rules with a given set of readings and says,
for every applicant, whether they qualify, their points, their rank and whether
they get a seat.

- With the catalog's params it runs the rules as written.
- With the readings that the R code actually uses, it must reproduce the R
  output exactly. If it does, the reading of the code is right.
- From there, changing one reading at a time back to the rules measures the
  effect of each difference: who would qualify, and who would get a seat.

It never runs or changes the R code: it only reads the R inputs and outputs.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

from .rrandom import runif

TIE_KEYS = {"income_group", "application_time", "draw"}


def load_catalog(path: Path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def catalog_params(catalog: dict) -> dict:
    """The readings that the rules document asks for, gathered from every rule."""
    params = {"closing_date": str(catalog["closing_date"])}
    for rule in catalog["rules"]:
        params.update(rule.get("params") or {})
    params["income_points"] = {int(k): v for k, v in params["income_points"].items()}
    return params


@dataclass
class Inputs:
    applicants: pd.DataFrame
    residents: pd.DataFrame
    tests: pd.DataFrame
    benefits: pd.DataFrame
    migration: pd.DataFrame


def load_inputs(code_dir: Path) -> Inputs:
    folder = Path(code_dir) / "input"

    def read(name: str) -> pd.DataFrame:
        return pd.read_csv(folder / name, dtype=str, keep_default_na=False)

    return Inputs(read("applicants.csv"), read("residents.csv"), read("tests.csv"), read("benefits.csv"), read("migration.csv"))


def load_outputs(code_dir: Path) -> dict[str, pd.DataFrame]:
    folder = Path(code_dir) / "output"
    names = ["eligibility", "scores", "ranking", "assignment", "run_info"]
    return {n: pd.read_csv(folder / f"{n}.csv", dtype=str, keep_default_na=False) for n in names if (folder / f"{n}.csv").exists()}


def run(inputs: Inputs, params: dict) -> pd.DataFrame:
    """One row per applicant, in the order of the applicant list."""
    p = dict(params)
    p["income_points"] = {int(k): v for k, v in p["income_points"].items()}
    unknown = set(p["tie_break"]) - TIE_KEYS
    if unknown:
        raise ValueError(f"unknown tie-break keys: {sorted(unknown)}")

    a = inputs.applicants.copy()
    close = date.fromisoformat(str(p["closing_date"]))
    births = [date.fromisoformat(b) for b in a["birth_date"]]
    a["age_at_close"] = [close.year - b.year - ((close.month, close.day) < (b.month, b.day)) for b in births]

    residents = inputs.residents.drop_duplicates("id_number", keep="first").set_index("id_number")["resident_status"]
    a["resident_status"] = a["id_number"].map(residents)
    scores = inputs.tests.assign(score=pd.to_numeric(inputs.tests["score"]))
    a["best_score"] = a["id_number"].map(scores.groupby("id_number")["score"].max())
    migration = inputs.migration.drop_duplicates("id_number", keep="first").set_index("id_number")["migration_status"]
    a["migration_status"] = a["id_number"].map(migration)
    foreign = a["id_type"].isin(p["foreign_id_types"])

    reason = pd.Series("", index=a.index)

    def first_reason(fails: pd.Series, label: str) -> None:
        reason[(reason == "") & fails] = label

    first_reason(a["age_at_close"] > p["max_age"], "age")
    first_reason(~a["resident_status"].isin(p["resident_statuses"]), "residency")
    first_reason(a["best_score"].isna(), "no test score")
    first_reason(foreign & ~a["migration_status"].isin(p["migration_statuses"]), "migration status")
    first_reason(a["applicant_id"].isin(p["exclude_ids"]), "manual")
    a["reason"] = reason
    a["qualifies"] = reason == ""

    q = a[a["qualifies"]].copy()
    groups = inputs.benefits.drop_duplicates("id_number", keep="first").set_index("id_number")["income_group"]
    q["income_group"] = pd.to_numeric(q["id_number"].map(groups))
    q["test_points"] = (q["best_score"] / p["test_score_max"] * p["test_points_max"]).round()
    q["income_points"] = [
        p["no_record_points"] if pd.isna(g) else p["income_points"].get(int(g), 0) for g in q["income_group"]
    ]
    q["district_points"] = q["district"].isin(p["priority_districts"]) * p["district_points"]
    q["total"] = q["test_points"] + q["income_points"] + q["district_points"]
    q["draw"] = runif(int(p["seed"]), len(q))

    sort_by = ["total"] + list(p["tie_break"])
    keys = q.assign(income_group=q["income_group"].fillna(99))
    order = keys.sort_values(sort_by, ascending=[False] + [True] * len(p["tie_break"]), kind="mergesort").index
    q.loc[order, "rank"] = range(1, len(q) + 1)

    q["seat"] = False
    by_rank = q.sort_values("rank")
    for program, n in p["seats"].items():
        winners = by_rank[by_rank["program"] == program].head(int(n)).index
        q.loc[winners, "seat"] = True

    cols = ["income_group", "test_points", "income_points", "district_points", "total", "draw", "rank", "seat"]
    a = a.join(q[cols])
    a["seat"] = a["seat"].eq(True)
    return a


def from_outputs(outputs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """The R results in the same shape as `run`, to compare them."""
    e = outputs["eligibility"].copy()
    e["qualifies"] = e["qualifies"] == "TRUE"
    r = outputs["ranking"].set_index("applicant_id")
    e["rank"] = e["applicant_id"].map(pd.to_numeric(r["rank"]))
    e["draw"] = e["applicant_id"].map(pd.to_numeric(r["draw"]))
    e["total"] = e["applicant_id"].map(pd.to_numeric(r["total"]))
    e["seat"] = e["applicant_id"].isin(set(outputs["assignment"]["applicant_id"]))
    return e


def compare(base: pd.DataFrame, other: pd.DataFrame) -> dict:
    """Who changes between two results. Lists hold applicant IDs, never other data."""
    b = base.set_index("applicant_id")
    o = other.set_index("applicant_id")
    both = b.index.intersection(o.index)
    ranked = both[b.loc[both, "rank"].notna() & o.loc[both, "rank"].notna()]
    draws = (b.loc[ranked, "draw"] - o.loc[ranked, "draw"]).abs()
    return {
        "qualify_gained": sorted(o.index[o["qualifies"] & ~b["qualifies"].reindex(o.index, fill_value=False)]),
        "qualify_lost": sorted(b.index[b["qualifies"] & ~o["qualifies"].reindex(b.index, fill_value=False)]),
        "seat_gained": sorted(o.index[o["seat"] & ~b["seat"].reindex(o.index, fill_value=False)]),
        "seat_lost": sorted(b.index[b["seat"] & ~o["seat"].reindex(b.index, fill_value=False)]),
        "rank_changed": sorted(ranked[b.loc[ranked, "rank"] != o.loc[ranked, "rank"]]),
        "max_draw_difference": float(draws.max()) if len(draws) else 0.0,
    }


def summarize(changes: dict) -> dict:
    return {k: (len(v) if isinstance(v, list) else v) for k, v in changes.items()}
