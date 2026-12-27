"""Agent 2 · code review: the scripts that count, prove and package the review."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from checks.common import write_csv
from checks.review import output_tests, replica, report, simulate, tables, verify
from checks.review.rrandom import runif

ROOT = Path(__file__).resolve().parent.parent
CODE = ROOT / "selection"
CATALOG = ROOT / "catalog" / "call-2026.yaml"
TESTS = ROOT / "catalog" / "call-2026.tests.py"
KEY = yaml.safe_load((ROOT / "eval" / "planted_code_issues.yaml").read_text(encoding="utf-8"))


def code_params() -> dict:
    params = replica.catalog_params(replica.load_catalog(CATALOG))
    params.update(KEY["code_reading"])
    params["seed"] = int(replica.load_outputs(CODE)["run_info"]["seed"].iloc[0])
    return params


def test_python_repeats_the_draw_in_the_r_output():
    out = replica.load_outputs(CODE)
    order = out["eligibility"].query("qualifies == 'TRUE'")["applicant_id"]
    draws = dict(zip(out["ranking"]["applicant_id"], out["ranking"]["draw"].astype(float)))
    mine = runif(int(out["run_info"]["seed"].iloc[0]), len(order))
    assert max(abs(draws[a] - d) for a, d in zip(order, mine)) < 1e-12


@pytest.mark.skipif(shutil.which("Rscript") is None, reason="needs R")
def test_python_repeats_r_bit_for_bit():
    script = "set.seed(20260930); cat(sprintf('%.17g', runif(1500)), sep='\\n')"
    got = subprocess.run(["Rscript", "-e", script], capture_output=True, text=True, check=True).stdout.split()
    assert [float(x) for x in got] == runif(20260930, 1500)


def test_the_replica_with_the_code_reading_reproduces_r():
    result = replica.run(replica.load_inputs(CODE), code_params())
    changes = replica.summarize(replica.compare(replica.from_outputs(replica.load_outputs(CODE)), result))
    assert changes["max_draw_difference"] < 1e-12
    assert {k: v for k, v in changes.items() if k != "max_draw_difference"} == dict.fromkeys(
        ["qualify_gained", "qualify_lost", "seat_gained", "seat_lost", "rank_changed"], 0
    )


@pytest.mark.parametrize("issue", [i for i in KEY["planted"] if "flip" in i], ids=lambda i: i["key"])
def test_each_planted_issue_changes_who_gets_a_seat(issue):
    params = code_params()
    params.update(issue["flip"])
    changes = replica.compare(replica.from_outputs(replica.load_outputs(CODE)), replica.run(replica.load_inputs(CODE), params))
    assert changes["seat_gained"] or changes["seat_lost"]


def test_output_tests_count_the_planted_cases():
    results, _ = output_tests.run_tests(CODE, CATALOG, TESTS)
    counts = {r["id"]: r["people"] for r in results}
    expected = KEY["tests_with_cases"]
    assert {k: v for k, v in counts.items() if v} == expected
    assert all(r["status"] == ("Has cases" if r["people"] else "No cases") for r in results)


# ----------------------------------------------------------------------------
# Verification of the subagent's work, and the decision package
# ----------------------------------------------------------------------------

def make_review(tmp_path: Path, effect_detail: str, **extra) -> Path:
    review = tmp_path / "review"
    review.mkdir()
    results, _ = output_tests.run_tests(CODE, CATALOG, TESTS)
    (review / "tests.json").write_text(json.dumps(results), encoding="utf-8")
    sim = {"id": "SIM-00", "title": "reading", "readings": {}, "changes": dict.fromkeys(["qualify_gained", "qualify_lost", "seat_gained", "seat_lost", "rank_changed"], 0)}
    (review / "simulations.json").write_text(json.dumps([sim]), encoding="utf-8")
    rules = replica.load_catalog(CATALOG)["rules"]
    matrix = [
        {"rule_id": r["id"], "stage": r["stage"], "rule": r["text"], "section": r["section"], "location": "01_eligibility.R:31",
         "what_the_code_does": "–", "tests": "", "agent_reading": "With observations" if r["id"] == "ELI-01" else "No observations",
         "observations": "OBS-01" if r["id"] == "ELI-01" else ""}
        for r in rules
    ]
    write_csv(review / "matrix.csv", matrix, verify.MATRIX_COLUMNS)
    obs = {"id": "OBS-01", "rule": "ELI-01", "type": "Rule", "location": "01_eligibility.R:31", "what_the_code_does": "Excludes ages over 29.",
           "what_the_rules_say": "Under 29 (§2.1).", "why_flagged": "One more year than the rule.", "effect": "Changes who qualifies",
           "effect_detail": effect_detail, "tests": "T-ELI-01", "proposal": "Decide the reading.", "history": ""}
    obs.update(extra)
    write_csv(review / "observations.csv", [obs], verify.OBS_COLUMNS)
    (review / "questions.md").write_text("# Questions\n\n1. Does 29 count (OBS-01)?\n", encoding="utf-8")
    return review


def problems(review: Path) -> list[str]:
    return [p for _, ps in verify.verify(review, CATALOG, CODE) for p in ps]


def test_verify_accepts_a_sourced_observation(tmp_path):
    assert problems(make_review(tmp_path, "7 applicants aged 29 qualify (T-ELI-01).")) == []


def test_verify_rejects_a_number_without_a_source(tmp_path):
    found = problems(make_review(tmp_path, "8 applicants aged 29 qualify (T-ELI-01)."))
    assert any("numbers that no cited test" in p for p in found)


def test_verify_rejects_grading_and_filled_decisions(tmp_path):
    found = problems(make_review(tmp_path, "7 applicants qualify (T-ELI-01).", why_flagged="A critical gap.", decision="Finding"))
    assert any("critical" in p for p in found)
    assert any("belongs to the team" in p for p in found)


def test_verify_rejects_people_in_the_text(tmp_path):
    someone = replica.load_inputs(CODE).applicants["applicant_id"].iloc[0]
    found = problems(make_review(tmp_path, f"7 applicants aged 29 qualify, among them {someone} (T-ELI-01)."))
    assert any("names people" in p for p in found)


def test_tables_write_the_csv_and_leave_the_decisions_to_the_team(tmp_path):
    review = make_review(tmp_path, "7 applicants aged 29 qualify (T-ELI-01).")
    matrix = verify.read_csv(review / "matrix.csv")
    obs = {k: v for k, v in verify.read_csv(review / "observations.csv")[0].items() if k not in verify.DECISION_COLUMNS}
    obs["location"] = ["01_eligibility.R:31", "02_scoring.R:15"]
    obs["what_the_code_does"] = 'Keeps people aged 29, "one more year", as in §2.1, with commas.'
    (review / "matrix.json").write_text(json.dumps(matrix), encoding="utf-8")
    (review / "observations.json").write_text(json.dumps([obs]), encoding="utf-8")
    assert tables.convert(review, "matrix") == (len(matrix), [])
    assert tables.convert(review, "observations") == (1, [])
    row = verify.read_csv(review / "observations.csv")[0]
    assert list(row) == verify.OBS_COLUMNS
    assert row["location"] == "01_eligibility.R:31 · 02_scoring.R:15"
    assert row["what_the_code_does"] == obs["what_the_code_does"]
    assert problems(review) == []

    (review / "observations.json").write_text(json.dumps([{**obs, "decision": "Finding"}]), encoding="utf-8")
    count, found = tables.convert(review, "observations")
    assert count == 0 and "the team fills them" in found[0]


def test_simulations_record_how_many_were_excluded_not_who(tmp_path):
    reading = tmp_path / "code_reading.yaml"
    reading.write_text(yaml.safe_dump(KEY["code_reading"]), encoding="utf-8")
    summary, _ = simulate.simulate(CODE, CATALOG, reading)
    assert summary["readings"]["exclude_ids"] == f"{len(KEY['code_reading']['exclude_ids'])} applicant IDs written in the code"
    assert not set(KEY["code_reading"]["exclude_ids"]) & set(json.dumps(summary).replace('"', " ").split())


def test_conflicts_hold_the_final_report_back(tmp_path):
    review = make_review(tmp_path, "7 applicants aged 29 qualify (T-ELI-01).")
    answers = review / "responses"
    answers.mkdir()
    (answers / "reviewer-a.csv").write_text("id,decision,reason\nOBS-01,Finding,One year off\n", encoding="utf-8")
    (answers / "reviewer-b.csv").write_text("id,decision,reason\nOBS-01,Not a finding,Rounding is fine\n", encoding="utf-8")
    assert report.build(review, CATALOG)["status"] == {"Conflict": 1}
    assert not (review / "send" / "final_report.md").exists()

    (answers / "reviewer-b.csv").write_text("id,decision,reason\nOBS-01,Finding,Agreed after the meeting\n", encoding="utf-8")
    assert report.build(review, CATALOG)["done"]
    assert "OBS-01" in (review / "send" / "final_report.md").read_text(encoding="utf-8")


def test_the_example_review_passes_verification():
    reviews = sorted((ROOT / "output" / "code-review").glob("*/observations.csv"))
    if not reviews:
        pytest.skip("no example review yet")
    review = reviews[-1].parent
    assert problems(review) == []
