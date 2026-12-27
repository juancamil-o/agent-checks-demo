**To:** data-steward@example.org  
**Cc:** program-lead@example.org  
**Subject:** REQ-103 · Social Benefits Registry: 1 alert, 1 to review

Hello,

We checked the Social Benefits Registry's reply to request REQ-103.

**To decide** (write your decision in decisions.csv):

- XC-103-01 · ALERT · 2 of the 5 fields we asked for did not arrive: registered_since, district_code.
- XC-103-02 · REVIEW · The column household_size is empty in every row.

**income_group**, most common values: 2 77 (32.6%), 3 64 (27.1%), 1 59 (25.0%), 4 36 (15.3%).

**Agent's note**

- Normal and could be ignored: only 236 of the 400 people came back, because this registry includes only people registered with it. The hash matches and every ID is one we sent.
- XC-103-01 needs a decision: the letter promises registration date and district code, but registered_since and district_code did not arrive. If the selection code takes districts from this reply, people in priority districts could miss 10 points (rule 3.3).
- XC-103-02: household_size is empty in every row, although the letter says it is sent. The points rules do not use it, so the effect on the ranking is likely none, but it suggests the export is incomplete.
- income_group, which gives the income points and breaks ties (rules 3.2 and 4.2), has 4 values and could be used if the missing fields are not needed.
- Suggestion: ask the registry to send the file again with the two missing columns and household_size filled in.

Attached: the report and decisions.csv. The rows behind each finding stay in the case folder and are not attached, because they hold personal data.

Agent checks demo
