**To:** data-steward@example.org  
**Cc:** program-lead@example.org  
**Subject:** REQ-101 · Residents Registry: 1 alert, 1 to review

Hello,

We checked the Residents Registry's reply to request REQ-101.

**To decide** (write your decision in decisions.csv):

- XC-101-01 · ALERT · 2 of the 400 people we sent did not come back.
- XC-101-02 · REVIEW · 1 person appears more than once (1 extra row).

**STATUS**, most common values: RESIDENT 349 (87.5%), NON-RESIDENT 23 (5.8%), PENDING 14 (3.5%), NOT FOUND 13 (3.3%).

**Agent's note**

- Normal and could be ignored: the hash matches, every ID is one we sent, STATUS arrived with the four values the letter defines, and most rows are RESIDENT (87.5%).
- XC-101-01 needs a decision: the letter says all 400 records are returned, but 2 people did not come back. Only "resident" counts (rule 2.2), so these two could be left out without the registry ever having answered about them.
- XC-101-02 needs a look: 1 person has an extra row. If the two rows carry different statuses, the one the selection code picks could decide whether that person qualifies.
- Not an alert: 14 rows are PENDING and 13 NOT FOUND. Neither counts as resident under rule 2.2, so you could confirm with the team how PENDING cases are meant to be handled.
- Suggestion: ask the registry to send the file again with all 400 people and one row each, rather than accept it as it is.

Attached: the report and decisions.csv. The rows behind each finding stay in the case folder and are not attached, because they hold personal data.

Agent checks demo
