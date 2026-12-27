# REQ-104 · Migration Office

**Reply:** MO_validation.xlsx · 40 rows · 40 people  
**Profile:** all: the agency returns everyone we sent, one row per person  
**What we sent:** migration_office.csv · 40 people · request REQ-104

## To decide

Nothing to decide: every check passed.

## Every other check

| Check | Level | Result |
|---|---|---|
| 1 · Hash | OK | 1 of 1 data files match the agency's manifest. |
| 2 · Records returned | OK | All 40 people we sent came back, in 40 rows. |
| 3 · IDs we sent | OK | Every ID in the reply is one we sent. |
| 4 · Variable | INFO | MIGRATION STATUS has 2 distinct values; the most common is REGULAR (95.0% of rows). |
| Requested fields | OK | All 2 fields we asked for arrived. |

## MIGRATION STATUS: most common values

| Value | Rows | Share |
|---|---|---|
| REGULAR | 38 | 95.0% |
| IRREGULAR | 2 | 5.0% |

## Agent's note

- Nothing needs a decision: the hash matches, all 40 people came back in 40 rows, every ID is one we sent and both requested fields arrived.
- Normal for this agency: we send it only foreign IDs and passports, so 40 records is the expected size.
- 38 rows are REGULAR and 2 IRREGULAR. Under rule 2.4 an irregular status does not qualify; this is the office's answer, not a fault in the file.
- The letter says the information is confidential and may only be used for this call, so you could check that the draft email's recipients are allowed to receive the report.
- Suggestion: the reply could be accepted.

## Trace

- Checked on 2026-12-26 22:13 UTC-05:00 with cross_checks.py 1.0.
- Fingerprint of the inputs: `e21c81a53d188b9e`.
- The rows behind each finding are in `detail/`, which stays on this machine and is never attached.
