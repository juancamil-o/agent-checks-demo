**To:** data-steward@example.org  
**Cc:** program-lead@example.org  
**Subject:** Files we sent: 1 alert, 0 to review

Hello,

We checked the files we sent to the agencies, against the applicant list.

**To decide** (write your decision in decisions.csv):

- XC-SENT-01 · ALERT · testing_board.csv: 1 ID not in the applicant list, and 1 applicant missing. 1 of the stray IDs is 1 or 2 characters away from a missing applicant: probably a typing slip in our file.

**Agent's note**

- Normal and could be ignored: all four files pass their hash, and the migration file holds 40 rows because it covers only foreign IDs and passports.
- XC-SENT-01 needs a decision: testing_board.csv has 1 ID that is not in the applicant list and lacks 1 applicant. The two IDs are close, so it is probably a typing slip in our file.
- At risk: the board was never asked about the missing applicant, who could be left out for having no score (rule 2.3).
- The results returned for the stray ID could belong to someone who did not apply, and should not be used for any applicant without checking.
- Suggestion: correct the file on our side, find where the slip came from, and send the board the corrected request together with the resend for REQ-102.

Attached: the report and decisions.csv. The rows behind each finding stay in the case folder and are not attached, because they hold personal data.

Agent checks demo
