# Files we sent

## To decide

| ID | Level | Check | What we found | People | Decision |
|---|---|---|---|---|---|
| XC-SENT-01 | ALERT | Files we sent | testing_board.csv: 1 ID not in the applicant list, and 1 applicant missing. 1 of the stray IDs is 1 or 2 characters away from a missing applicant: probably a typing slip in our file. | 2 | pending |

## Agent's note

- Normal and could be ignored: all four files pass their hash, and the migration file holds 40 rows because it covers only foreign IDs and passports.
- XC-SENT-01 needs a decision: testing_board.csv has 1 ID that is not in the applicant list and lacks 1 applicant. The two IDs are close, so it is probably a typing slip in our file.
- At risk: the board was never asked about the missing applicant, who could be left out for having no score (rule 2.3).
- The results returned for the stray ID could belong to someone who did not apply, and should not be used for any applicant without checking.
- Suggestion: correct the file on our side, find where the slip came from, and send the board the corrected request together with the resend for REQ-102.

## Trace

- Checked on 2026-12-26 22:13 UTC-05:00 with cross_checks.py 1.0.
- Fingerprint of the inputs: `240118b6097a8ade`.
- The rows behind each finding are in `detail/`, which stays on this machine and is never attached.
