# REQ-103 · Social Benefits Registry

**Reply:** SBR_matches.xlsx · 236 rows · 236 people  
**Profile:** matches_only: the agency returns only the people it has on record  
**What we sent:** generic.csv · 400 people · request REQ-103

## To decide

| ID | Level | Check | What we found | People | Decision |
|---|---|---|---|---|---|
| XC-103-01 | ALERT | Requested fields | 2 of the 5 fields we asked for did not arrive: registered_since, district_code. |  | pending |
| XC-103-02 | REVIEW | Empty columns | The column household_size is empty in every row. |  | pending |

## Every other check

| Check | Level | Result |
|---|---|---|
| 1 · Hash | OK | 1 of 1 data files match the agency's manifest. |
| 2 · Records returned | INFO | 236 of the 400 people we sent are on the agency's record (59.0%). |
| 3 · IDs we sent | OK | Every ID in the reply is one we sent. |
| 4 · Variable | INFO | income_group has 4 distinct values; the most common is 2 (32.6% of rows). |

## income_group: most common values

| Value | Rows | Share |
|---|---|---|
| 2 | 77 | 32.6% |
| 3 | 64 | 27.1% |
| 1 | 59 | 25.0% |
| 4 | 36 | 15.3% |

## Agent's note

- Normal and could be ignored: only 236 of the 400 people came back, because this registry includes only people registered with it. The hash matches and every ID is one we sent.
- XC-103-01 needs a decision: the letter promises registration date and district code, but registered_since and district_code did not arrive. If the selection code takes districts from this reply, people in priority districts could miss 10 points (rule 3.3).
- XC-103-02: household_size is empty in every row, although the letter says it is sent. The points rules do not use it, so the effect on the ranking is likely none, but it suggests the export is incomplete.
- income_group, which gives the income points and breaks ties (rules 3.2 and 4.2), has 4 values and could be used if the missing fields are not needed.
- Suggestion: ask the registry to send the file again with the two missing columns and household_size filled in.

## Trace

- Checked on 2026-12-26 22:13 UTC-05:00 with cross_checks.py 1.0.
- Fingerprint of the inputs: `273369d646494bd5`.
- The rows behind each finding are in `detail/`, which stays on this machine and is never attached.
