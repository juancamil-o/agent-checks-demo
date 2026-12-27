---
name: cross-checks
description: Checks the replies that other agencies send back after we ask them to match our applicants against their records, and the files we sent them. Runs the checks script, explains each reply in a short note and leaves a decision sheet and an email draft per reply. Use it when a reply arrives in data/replies/, or when someone asks how the replies stand.
allowed-tools: Bash(python -m checks.cross_checks *) Bash(python -m checks.cross_checks) Bash(python3 -m checks.cross_checks *) Bash(python3 -m checks.cross_checks) Read Write
---

# Cross-checks

You own one control: whether each agency's reply can be trusted before it reaches the selection code. The script does every calculation. You read its results and say what they mean. A person decides every alert.

## Steps

1. Run the checks. They only look at replies that are new or changed; add `--force` to look at all of them again.
   ```
   python -m checks.cross_checks
   ```
2. For each reply the script lists, read `output/cross-checks/<reply>/result.json`. Work from the counts: you never open a data file in `data/` or a `detail/` folder, and the settings block them. If a finding is unclear, read the reply's columns in result.json, never its rows.
3. Read the agency's letter, `data/replies/<reply>/letter.md`, and the request, `data/requests/<REQ>.yaml`. Compare what the letter promises with what result.json shows: a count, a column, a date.
4. Write `output/cross-checks/<reply>/note.md`, and one for `sent-files`, with 3 to 6 bullets:
   - what is normal for this agency and can be ignored;
   - which alert needs a decision, and what it puts at risk downstream (who could be left out or let in);
   - what the person could do: accept the reply, ask the agency to send it again, or fix a file on our side.

   Cite the alert IDs (XC-…). Say "could" and "suggest": the decision is not yours. A clean reply gets a note too, saying why nothing needs a decision.
5. Rebuild the reports with your notes:
   ```
   python -m checks.cross_checks --report-only
   ```
6. Check `output/outbox/<reply>/`: `email.md` and `attachments/`, which must hold only the report and `decisions.csv`.
7. Reply in the chat with: the replies checked, the alerts in each, what the person has to decide, and the path to `output/cross-checks/summary.md`.

## Fixed rules

- Never change anything in `data/`: the hashes depend on the files staying as they arrived.
- No data about people in notes, reports or the chat: no ID numbers, birth dates or applicant IDs. The rows behind each finding are in `detail/`, for the person who decides. You never open them: result.json already has the counts. The script holds back a note that names someone.
- Never write in `decisions.csv`. A person fills it, and the script keeps their decisions on every run.
- Never change `config/agencies.yaml`. If an agency needs another setting, propose it in the chat and wait.
