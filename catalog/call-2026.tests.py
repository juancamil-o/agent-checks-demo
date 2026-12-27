"""Tests on the outputs for the 2026 call: one or more per rule in the catalog.

Each test turns a rule's condition into a count of people. None of them grades.
The code review reads these counts next to the code to say where each one comes
from and what it changes.
"""

import numpy as np
import pandas as pd

from checks.review import replica
from checks.review.output_tests import Result, output_test
from checks.review.rrandom import runif

# Exclusion reasons written by the code, and the rule that allows each one.
REASONS = {"age": "ELI-01", "residency": "ELI-02", "no test score": "ELI-03", "migration status": "ELI-04"}


def qualified(ctx) -> pd.DataFrame:
    return ctx.people[ctx.people["qualifies"]]


@output_test("T-ELI-01", "ELI-01", "Qualified applicants over the age limit on the closing date")
def over_age(ctx):
    p = qualified(ctx)
    cases = p[p["age_at_close"] > ctx.params["max_age"]]
    table = [{"age on the closing date": int(a), "qualified": int(n)} for a, n in cases["age_at_close"].value_counts().sort_index().items()]
    return Result(cases["applicant_id"].tolist(), table, f"The catalog allows ages up to {ctx.params['max_age']} on {ctx.params['closing_date']}.")


@output_test("T-ELI-02", "ELI-02", "Qualified applicants whose residency status is not «resident»")
def residency(ctx):
    p = qualified(ctx)
    cases = p[~p["resident_status"].isin(ctx.params["resident_statuses"])]
    table = [{"residency status": s or "(none)", "qualified": int(n)} for s, n in cases["resident_status"].value_counts().items()]
    return Result(cases["applicant_id"].tolist(), table)


@output_test("T-ELI-03", "ELI-03", "Qualified applicants without a test score, or whose score is not their best")
def test_score(ctx):
    p = ctx.people
    scores = ctx.inputs.tests.assign(score=pd.to_numeric(ctx.inputs.tests["score"]))
    best = p["id_number"].map(scores.groupby("id_number")["score"].max())
    no_score = p["qualifies"] & p["best_score"].isna()
    not_best = p["qualifies"] & p["best_score"].notna() & (p["best_score"] != best)
    return Result(p[no_score | not_best]["applicant_id"].tolist(), {"qualified without a score": int(no_score.sum()), "score is not their best": int(not_best.sum())})


@output_test("T-ELI-04", "ELI-04", "Qualified foreign IDs and passports without a regular migration status")
def migration(ctx):
    p = qualified(ctx)
    foreign = p[p["id_type"].isin(ctx.params["foreign_id_types"])]
    cases = foreign[~foreign["migration_status"].isin(ctx.params["migration_statuses"])]
    return Result(cases["applicant_id"].tolist(), {"qualified foreign IDs and passports": len(foreign), "without a regular status": len(cases)})


@output_test("T-ELI-05", "ELI-05", "Applicants excluded for a reason that no rule in 2.1 to 2.4 gives")
def other_reasons(ctx):
    p = ctx.people
    excluded = p[~p["qualifies"]]
    table = [{"reason in the output": r, "rule": REASONS.get(r, "none"), "applicants": int(n)} for r, n in excluded["reason"].value_counts().items()]
    cases = excluded[~excluded["reason"].isin(list(REASONS))]
    return Result(cases["applicant_id"].tolist(), table)


@output_test("T-SCO-01", "SCO-01", "Test points different from score / 500 × 60, rounded")
def test_points(ctx):
    q = qualified(ctx)
    expected = (q["best_score"] / ctx.params["test_score_max"] * ctx.params["test_points_max"]).round()
    cases = q[q["test_points"] != expected]
    return Result(cases["applicant_id"].tolist(), {"qualified": len(q), "different": len(cases)})


@output_test("T-SCO-02", "SCO-02", "Income points different from the table in 3.2")
def income_points(ctx):
    q = qualified(ctx)
    points = {int(k): v for k, v in ctx.params["income_points"].items()}

    def expected(g):
        return ctx.params["no_record_points"] if pd.isna(g) else points.get(int(g), 0)

    want = q["income_group"].map(expected)
    cases = q[q["income_points"] != want]
    rows = []
    for g, grp in q.groupby(q["income_group"].fillna(0)):
        rows.append({
            "income group": "no record" if g == 0 else int(g),
            "points in 3.2": expected(np.nan if g == 0 else g),
            "points in the output": ", ".join(str(int(x)) for x in sorted(set(grp["income_points"]))),
            "qualified": len(grp),
        })
    return Result(cases["applicant_id"].tolist(), rows)


@output_test("T-SCO-03", "SCO-03", "District points different from 3.3")
def district_points(ctx):
    q = qualified(ctx)
    want = q["district"].isin(ctx.params["priority_districts"]) * ctx.params["district_points"]
    cases = q[q["district_points"] != want]
    return Result(cases["applicant_id"].tolist(), {"qualified": len(q), "different": len(cases)})


@output_test("T-SCO-04", "SCO-04", "Totals different from the sum of their three parts")
def totals(ctx):
    q = qualified(ctx)
    cases = q[q["total"] != q["test_points"] + q["income_points"] + q["district_points"]]
    return Result(cases["applicant_id"].tolist(), {"qualified": len(q), "different": len(cases)})


@output_test("T-ORD-01", "ORD-01", "Places where the total goes up as the rank goes down")
def order_by_total(ctx):
    r = qualified(ctx).sort_values("rank")
    up = r["total"].diff() > 0
    return Result(r[up]["applicant_id"].tolist(), {"ranked": len(r), "places where the total goes up": int(up.sum())})


@output_test("T-ORD-02", "ORD-02", "Tied applicants in another order than 4.2 gives")
def ties(ctx):
    r = qualified(ctx).copy()
    keys = r.assign(income_group=r["income_group"].fillna(99))
    order = keys.sort_values(["total", "income_group", "application_time", "draw"], ascending=[False, True, True, True], kind="mergesort").index
    want = pd.Series(range(1, len(r) + 1), index=order)
    tied = r.groupby("total")["applicant_id"].transform("count") > 1
    moved = tied & (r["rank"] != want.reindex(r.index))
    groups = r[tied].groupby("total")
    reordered = sum(1 for _, g in groups if (g["rank"] != want.reindex(g.index)).any())
    table = {"applicants in a tie": int(tied.sum()), "groups of tied totals": groups.ngroups, "groups in another order": reordered, "applicants in another place": int(moved.sum())}
    return Result(r[moved]["applicant_id"].tolist(), table, "Uses the output's own draw as the last key, so it only looks at the order of the keys.")


@output_test("T-ORD-03", "ORD-03", "Draw numbers that do not come from the published seed")
def draw(ctx):
    q = qualified(ctx)  # in the order of the applicant list, as 4.3 says
    info = ctx.outputs.get("run_info")
    logged = int(info["seed"].iloc[0]) if info is not None and len(info) else None
    published = int(ctx.params["seed"])
    got = q["draw"].to_numpy()
    same_published = np.abs(got - np.array(runif(published, len(q)))) < 1e-9
    table = {
        "qualified applicants": len(q),
        "seed in 4.3": published,
        "seed logged by the run": logged if logged is not None else "not logged",
        "run date logged": info["run_date"].iloc[0] if info is not None and len(info) else "not logged",
        "draws equal to the published seed's": int(same_published.sum()),
    }
    if logged is not None:
        table["draws equal to the logged seed's"] = int((np.abs(got - np.array(runif(logged, len(q)))) < 1e-9).sum())
    note = "The draw is repeated in Python with R's own generator (checks/review/rrandom.py), so this needs no R."
    return Result(q[~same_published]["applicant_id"].tolist(), table, note)


@output_test("T-ASG-01", "ASG-01", "Seats assigned beyond the seats in 5.1")
def seats(ctx):
    p = ctx.people
    rows, cases = [], []
    for program, n in ctx.params["seats"].items():
        got = p[p["seat"] & (p["program"] == program)].sort_values("rank")
        rows.append({"program": program, "seats in 5.1": int(n), "seats assigned": len(got)})
        cases += got["applicant_id"].tolist()[int(n):]
    return Result(cases, rows, "The people counted are the lowest ranked with a seat in each program over its limit.")


@output_test("T-ASG-02", "ASG-02", "Applicants without a seat while someone ranked below them in their program got one")
def seat_order(ctx):
    p = qualified(ctx)
    cases = []
    for _, g in p.groupby("program"):
        g = g.sort_values("rank")
        if g["seat"].any():
            last = g.loc[g["seat"], "rank"].max()
            cases += g[~g["seat"] & (g["rank"] < last)]["applicant_id"].tolist()
    return Result(cases, {"qualified": len(p), "skipped": len(cases)})


@output_test("T-REP-01", "—", "Who changes if the rules run exactly as the catalog writes them")
def rules_as_written(ctx):
    changes = replica.compare(replica.from_outputs(ctx.outputs), ctx.rules_run())
    table = {
        "would qualify only under the catalog": len(changes["qualify_gained"]),
        "qualify only in the R output": len(changes["qualify_lost"]),
        "would get a seat only under the catalog": len(changes["seat_gained"]),
        "have a seat only in the R output": len(changes["seat_lost"]),
    }
    people = changes["qualify_gained"] + changes["qualify_lost"] + changes["seat_gained"] + changes["seat_lost"]
    note = "The replica (checks/review/replica.py) runs the catalog in Python. This test says how much changes, not why: the code reading and the simulations do."
    return Result(people, table, note)
