# REQ-102 · National Testing Board

**Reply:** NTB_results.xlsx · 578 rows · 400 people  
**Profile:** all_multiple: the agency returns everyone we sent, with several rows per person when needed  
**What we sent:** testing_board.csv · 400 people · request REQ-102

## To decide

| ID | Level | Check | What we found | People | Decision |
|---|---|---|---|---|---|
| XC-102-01 | ALERT | 1 · Hash | NTB_results.xlsx does not match the SHA-256 in the agency's manifest: it changed after the manifest was made, or it is not the file they sent. |  | pending |
| XC-102-02 | ALERT | 4 · Match flag | 4 rows have no Y or N in match: every row must say whether the person matched. | 4 | pending |
| XC-102-03 | REVIEW | Agency's record | 3 people have a different birth_date in the agency's record than in ours (3 with day and month swapped). | 3 | pending |

## Every other check

| Check | Level | Result |
|---|---|---|
| 2 · Records returned | OK | All 400 people we sent came back, in 578 rows. |
| 3 · IDs we sent | OK | Every ID in the reply is one we sent. |
| 4 · Variable | INFO | match has 3 distinct values; the most common is Y (93.6% of rows). |
| Requested fields | OK | All 3 fields we asked for arrived. |

## match: most common values

| Value | Rows | Share |
|---|---|---|
| Y | 541 | 93.6% |
| N | 33 | 5.7% |
| (empty) | 4 | 0.7% |

## Agent's note

- Normal and could be ignored: several rows per person (578 rows for 400 people) is what the letter describes. Everyone in the file we sent came back and all requested fields arrived, but that file has its own problem (XC-SENT-01).
- XC-102-01 is the most serious: the file does not match the SHA-256 in the board's manifest. Until this is explained, no score in it can be relied on, for who qualifies (rule 2.3) or for test points (rule 3.1).
- XC-102-02: 4 rows have neither Y nor N in match, although the letter says each row carries one. A sitting could be counted or dropped wrongly, which could change a person's highest score.
- XC-102-03: 3 people have day and month swapped between the board's birth date and ours. We do not know which record is right; it could matter for the under-29 limit (rule 2.1), so you could check them against a source document.
- Suggestion: do not accept this file. Ask the board to send it again with a matching manifest and Y or N on every row, ideally after correcting our sent file so one request covers both.

## Trace

- Checked on 2026-12-26 22:13 UTC-05:00 with cross_checks.py 1.0.
- Fingerprint of the inputs: `810defe65b0fa0e9`.
- The rows behind each finding are in `detail/`, which stays on this machine and is never attached.
