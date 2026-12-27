# REQ-101 · Residents Registry

**Reply:** RR_reply_2026-10-03.csv · 399 rows · 398 people  
**Profile:** all: the agency returns everyone we sent, one row per person  
**What we sent:** residents_registry.csv · 400 people · request REQ-101

## To decide

| ID | Level | Check | What we found | People | Decision |
|---|---|---|---|---|---|
| XC-101-01 | ALERT | 2 · Records returned | 2 of the 400 people we sent did not come back. | 2 | pending |
| XC-101-02 | REVIEW | Repeated IDs | 1 person appears more than once (1 extra row). | 1 | pending |

## Every other check

| Check | Level | Result |
|---|---|---|
| 1 · Hash | OK | 1 of 1 data files match the agency's manifest. |
| 3 · IDs we sent | OK | Every ID in the reply is one we sent. |
| 4 · Variable | INFO | STATUS has 4 distinct values; the most common is RESIDENT (87.5% of rows). |
| Requested fields | OK | All 1 fields we asked for arrived. |

## STATUS: most common values

| Value | Rows | Share |
|---|---|---|
| RESIDENT | 349 | 87.5% |
| NON-RESIDENT | 23 | 5.8% |
| PENDING | 14 | 3.5% |
| NOT FOUND | 13 | 3.3% |

## Agent's note

- Normal and could be ignored: the hash matches, every ID is one we sent, STATUS arrived with the four values the letter defines, and most rows are RESIDENT (87.5%).
- XC-101-01 needs a decision: the letter says all 400 records are returned, but 2 people did not come back. Only "resident" counts (rule 2.2), so these two could be left out without the registry ever having answered about them.
- XC-101-02 needs a look: 1 person has an extra row. If the two rows carry different statuses, the one the selection code picks could decide whether that person qualifies.
- Not an alert: 14 rows are PENDING and 13 NOT FOUND. Neither counts as resident under rule 2.2, so you could confirm with the team how PENDING cases are meant to be handled.
- Suggestion: ask the registry to send the file again with all 400 people and one row each, rather than accept it as it is.

## Trace

- Checked on 2026-12-26 22:13 UTC-05:00 with cross_checks.py 1.0.
- Fingerprint of the inputs: `7d54dc836d94d635`.
- The rows behind each finding are in `detail/`, which stays on this machine and is never attached.
