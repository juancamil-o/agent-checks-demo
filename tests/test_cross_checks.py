"""Agent 1 · cross-checks: the script finds every planted problem, and only those."""

import json
from pathlib import Path

import pytest
import yaml

from checks import cross_checks, decisions
from checks.common import read_csv, read_table, write_csv

ROOT = Path(__file__).resolve().parent.parent
KEY = yaml.safe_load((ROOT / "eval" / "planted_cross_checks.yaml").read_text(encoding="utf-8"))


@pytest.fixture
def run(tmp_path):
    cross_checks.run(ROOT, tmp_path / "cc", tmp_path / "outbox", force=True)
    return tmp_path


def open_findings(out: Path) -> dict:
    found = {}
    for path in (out / "cc").glob("*/result.json"):
        for f in json.loads(path.read_text(encoding="utf-8"))["findings"]:
            if f.get("id"):
                found[f["id"]] = (path.parent.name, f)
    return found


def test_finds_every_planted_problem_and_nothing_else(run):
    found = open_findings(run)
    planted = {p["id"]: p for p in KEY["planted"]}
    assert set(found) == set(planted)
    for alert_id, p in planted.items():
        folder, f = found[alert_id]
        assert (folder, f["level"], f["key"]) == (p["check"], p["level"], p["key"])
        if "people" in p:
            assert f["people"] == p["people"]


def test_the_clean_reply_has_nothing_to_decide(run):
    for check in KEY["clean"]:
        result = json.loads((run / "cc" / check / "result.json").read_text(encoding="utf-8"))
        assert not [f for f in result["findings"] if f.get("id")]


def test_ids_and_decisions_survive_a_new_run(tmp_path):
    out, box = tmp_path / "cc", tmp_path / "outbox"
    cross_checks.run(ROOT, out, box, force=True)
    sheet = out / "REQ-101-residents-registry" / "decisions.csv"
    rows = read_csv(sheet)
    rows[0].update(decision="ask the agency to resend", decided_by="data steward", decided_on="2026-10-06")
    write_csv(sheet, rows, decisions.COLUMNS)

    cross_checks.run(ROOT, out, box, force=True)
    again = read_csv(sheet)
    assert [r["alert_id"] for r in again] == [r["alert_id"] for r in rows]
    assert again[0]["decision"] == "ask the agency to resend"
    summary = (out / "summary.md").read_text(encoding="utf-8").split("## Waiting for a decision")[1]
    assert rows[0]["alert_id"] not in summary
    assert rows[1]["alert_id"] in summary


def test_unchanged_replies_are_skipped(tmp_path, capsys):
    cross_checks.run(ROOT, tmp_path / "cc", tmp_path / "outbox")
    capsys.readouterr()
    cross_checks.run(ROOT, tmp_path / "cc", tmp_path / "outbox")
    assert "checked" not in capsys.readouterr().out


def test_the_outbox_never_attaches_the_detail(run):
    for box in (run / "outbox").iterdir():
        assert sorted(p.name for p in (box / "attachments").iterdir()) == ["decisions.csv", "report.md"]


def test_no_applicant_id_leaves_the_detail_folder(run):
    ids = set(read_table(ROOT / "data" / "applicants.csv")["id_number"])
    files = [p for p in run.rglob("*") if p.is_file() and "detail" not in p.parts]
    assert files
    for path in files:
        text = path.read_text(encoding="utf-8-sig")
        assert not [i for i in ids if i in text], path


def test_a_note_that_names_people_is_held_back(run):
    someone = read_table(ROOT / "data" / "sent" / "residents_registry.csv")["id_number"].iloc[0]
    folder = run / "cc" / "REQ-101-residents-registry"
    (folder / "note.md").write_text(f"- The person with ID {someone} is missing.\n", encoding="utf-8")
    cross_checks.run(ROOT, run / "cc", run / "outbox", report_only=True)
    assert someone not in (folder / "report.md").read_text(encoding="utf-8")
    assert someone not in (run / "outbox" / folder.name / "email.md").read_text(encoding="utf-8")
    assert "held back" in (run / "cc" / "summary.md").read_text(encoding="utf-8")

    (folder / "note.md").write_text("- Two people are missing (XC-101-01).\n", encoding="utf-8")
    cross_checks.run(ROOT, run / "cc", run / "outbox", report_only=True)
    assert "Two people are missing" in (run / "outbox" / folder.name / "email.md").read_text(encoding="utf-8")
