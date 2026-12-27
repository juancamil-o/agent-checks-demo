**To:** data-steward@example.org  
**Cc:** program-lead@example.org  
**Subject:** REQ-102 · National Testing Board: 2 alerts, 1 to review

Hello,

We checked the National Testing Board's reply to request REQ-102.

**To decide** (write your decision in decisions.csv):

- XC-102-01 · ALERT · NTB_results.xlsx does not match the SHA-256 in the agency's manifest: it changed after the manifest was made, or it is not the file they sent.
- XC-102-02 · ALERT · 4 rows have no Y or N in match: every row must say whether the person matched.
- XC-102-03 · REVIEW · 3 people have a different birth_date in the agency's record than in ours (3 with day and month swapped).

**match**, most common values: Y 541 (93.6%), N 33 (5.7%), (empty) 4 (0.7%).

**Agent's note**

- Normal and could be ignored: several rows per person (578 rows for 400 people) is what the letter describes. Everyone in the file we sent came back and all requested fields arrived, but that file has its own problem (XC-SENT-01).
- XC-102-01 is the most serious: the file does not match the SHA-256 in the board's manifest. Until this is explained, no score in it can be relied on, for who qualifies (rule 2.3) or for test points (rule 3.1).
- XC-102-02: 4 rows have neither Y nor N in match, although the letter says each row carries one. A sitting could be counted or dropped wrongly, which could change a person's highest score.
- XC-102-03: 3 people have day and month swapped between the board's birth date and ours. We do not know which record is right; it could matter for the under-29 limit (rule 2.1), so you could check them against a source document.
- Suggestion: do not accept this file. Ask the board to send it again with a matching manifest and Y or N on every row, ideally after correcting our sent file so one request covers both.

Attached: the report and decisions.csv. The rows behind each finding stay in the case folder and are not attached, because they hold personal data.

Agent checks demo
