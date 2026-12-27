"""The guardrails are configuration, not advice: Claude's settings block what the instructions forbid."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]


def test_claude_cannot_read_the_answer_key_or_any_data_about_people():
    for rule in [
        "Read(./eval/**)", "Read(./tests/**)", "Read(./data/generate.py)",
        "Read(./data/**/*.csv)", "Read(./data/**/*.xlsx)", "Read(./selection/input/**)",
        "Read(./output/**/detail/**)", "Grep", "Bash(cat *)", "Bash(head *)", "Bash(grep *)",
    ]:
        assert rule in SETTINGS["deny"], rule


def test_claude_cannot_change_the_inputs_or_push():
    for rule in ["Edit(./data/**)", "Edit(./selection/**)", "Edit(./rules/**)", "Edit(./catalog/**)", "Edit(./config/**)", "Bash(git push *)"]:
        assert rule in SETTINGS["deny"], rule


def test_the_only_commands_allowed_are_the_check_scripts():
    assert SETTINGS["allow"]
    assert all(rule.startswith(("Bash(python -m checks.", "Bash(python3 -m checks.")) for rule in SETTINGS["allow"])
