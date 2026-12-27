# Cross-checks · summary

One row per reply, plus the files we sent. Each link opens its report.

| Reply | Alerts | To review | Waiting for a decision | Agent's note |
|---|---|---|---|---|
| [REQ-101 · Residents Registry](REQ-101-residents-registry/report.md) | 1 | 1 | 2 | yes |
| [REQ-102 · National Testing Board](REQ-102-testing-board/report.md) | 2 | 1 | 3 | yes |
| [REQ-103 · Social Benefits Registry](REQ-103-social-benefits/report.md) | 1 | 1 | 2 | yes |
| [REQ-104 · Migration Office](REQ-104-migration-office/report.md) | 0 | 0 | 0 | yes |
| [Files we sent](sent-files/report.md) | 1 | 0 | 1 | yes |

## Waiting for a decision

| ID | Reply | Level | What we found |
|---|---|---|---|
| XC-101-01 | REQ-101 · Residents Registry | ALERT | 2 of the 400 people we sent did not come back. |
| XC-101-02 | REQ-101 · Residents Registry | REVIEW | 1 person appears more than once (1 extra row). |
| XC-102-01 | REQ-102 · National Testing Board | ALERT | NTB_results.xlsx does not match the SHA-256 in the agency's manifest: it changed after the manifest was made, or it is not the file they sent. |
| XC-102-02 | REQ-102 · National Testing Board | ALERT | 4 rows have no Y or N in match: every row must say whether the person matched. |
| XC-102-03 | REQ-102 · National Testing Board | REVIEW | 3 people have a different birth_date in the agency's record than in ours (3 with day and month swapped). |
| XC-103-01 | REQ-103 · Social Benefits Registry | ALERT | 2 of the 5 fields we asked for did not arrive: registered_since, district_code. |
| XC-103-02 | REQ-103 · Social Benefits Registry | REVIEW | The column household_size is empty in every row. |
| XC-SENT-01 | Files we sent | ALERT | testing_board.csv: 1 ID not in the applicant list, and 1 applicant missing. 1 of the stray IDs is 1 or 2 characters away from a missing applicant: probably a typing slip in our file. |

## Trace

- REQ-101 · Residents Registry: checked on 2026-12-26 22:13 UTC-05:00, inputs `7d54dc836d94d635`.
- REQ-102 · National Testing Board: checked on 2026-12-26 22:13 UTC-05:00, inputs `810defe65b0fa0e9`.
- REQ-103 · Social Benefits Registry: checked on 2026-12-26 22:13 UTC-05:00, inputs `273369d646494bd5`.
- REQ-104 · Migration Office: checked on 2026-12-26 22:13 UTC-05:00, inputs `e21c81a53d188b9e`.
- Files we sent: checked on 2026-12-26 22:13 UTC-05:00, inputs `240118b6097a8ade`.
