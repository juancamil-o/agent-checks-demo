# agent-checks-demo

Two agents that check a made-up scholarship assignment. Each one owns one control. Scripts count, Claude explains, and a person closes every alert. All data is invented: no real person, agency or city is behind it.

## Agents

| Agent | Skill | Owns |
|---|---|---|
| cross-checks | `/cross-checks` | Whether each agency's reply, and each file we sent, can be trusted |
| code review | `/code-review`, with the `code-reviewer` subagent | Whether the selection code in R does what the rules say |

## Rules for Claude in this repo

- **Scripts count, you explain.** Never read a data file or a `detail/` folder into the conversation; `.claude/settings.json` blocks them for the file tools and the usual shell readers. Run the scripts in `checks/` and read what they write: `result.json`, `tests.json`, `simulations.json`.
- **No data about people** in notes, reports, observations, emails or the chat: no ID numbers, birth dates or applicant IDs. They stay in `detail/` folders, which are never attached and never committed.
- **No alert closes itself.** Never write in a decision sheet or in `responses/`.
- **Inputs stay as they arrived.** Never change `data/`, `selection/`, `rules/`, `catalog/` or `config/`. Propose changes in the chat.
- **Do not read `eval/` or `tests/`.** They hold the answer key used to score the agents.

## Without Claude

```
python -m checks.cross_checks --force
python -m checks.review.output_tests --code selection --catalog catalog/call-2026.yaml --tests catalog/call-2026.tests.py --out output/code-review/local
python -m pytest
```
