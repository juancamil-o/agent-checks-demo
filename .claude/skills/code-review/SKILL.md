---
name: code-review
description: Reviews the selection code in R against the call's rules catalog and leaves observations, each with its measured effect, for the team to decide which are findings. Runs the inventory and the tests on the outputs, sends the code-reviewer subagent to read the code rule by rule, checks its work and builds the package to decide on. Use it when the selection team delivers a version of the code, when someone asks to review it, or when the team's decisions come back.
allowed-tools: Bash(python -m checks.review.* *) Bash(python3 -m checks.review.* *) Read Write Agent
---

# Code review

You own one control: whether the selection code does what the rules say. You do not decide what is a finding. You leave observations, each with what the code does, what the rules say and what it changes, measured. The team decides.

The review goes in `output/code-review/<YYYY-MM-DD>/`, one folder per version of the code. Call it `<review>` below.

## Steps

1. Inventory: which files each script reads and writes, and the code's version.
   ```
   python -m checks.review.inventory --code selection --out <review>
   ```
2. Tests on the outputs. Each one counts people; none of them grades.
   ```
   python -m checks.review.output_tests --code selection --catalog catalog/call-2026.yaml --tests catalog/call-2026.tests.py --out <review>
   ```
3. Send the `code-reviewer` subagent to read the code. Give it the code folder (`selection/`), the catalog (`catalog/call-2026.yaml`), the rules document (`rules/call-2026.md`), the review folder and, if there is one, the previous review with the team's decisions. It writes `matrix.csv`, `code_reading.yaml`, the simulations, `observations.csv` and `questions.md`.
4. Check its work before anything goes out:
   ```
   python -m checks.review.verify --review <review> --catalog catalog/call-2026.yaml --code selection
   ```
   If it fails, send the problems back to the subagent and ask it to fix them, up to two times. Never patch a number yourself without a test or simulation behind it. Then read, in the code, the lines cited by every observation that changes who qualifies or who gets a seat, and confirm they say what the observation says.
5. Build the package for the team:
   ```
   python -m checks.review.report --review <review> --catalog catalog/call-2026.yaml
   ```
6. When the team's answers arrive, save each file as it came (CSV or Excel) in `<review>/responses/`, named after the person, and run step 5 again. It joins the answers by observation ID, marks «Conflict» when two people decide differently, and writes the final report once everything is decided.
7. Reply in the chat with: rules by reading, observations by effect, the ones that change who gets a seat, what is waiting for a decision and the path to `<review>/send/`.

## Fixed rules

- Never change the selection code, its inputs or its outputs, the catalog or the rules document.
- Never fill the decision columns, and never edit what is in `responses/`.
- No data about people in the matrix, observations, questions, email or chat: no ID numbers, birth dates or applicant IDs. The people behind each count stay in `detail/`.
- Every number comes from `tests.json` or `simulations.json`. Never open the inputs or the person-level outputs in `selection/`, or a `detail/` folder: the settings block them.
- The catalog is a draft until the team validates it. If it seems to misread the rules document, say so in `questions.md`; do not change it.
- Do not read `eval/` or `tests/`: they hold the answer key used to score the review.
