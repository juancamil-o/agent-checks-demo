# Code review · call-2026 · code version `74303a76` · to decide

**Status:** 11 observations · 10 decided · 1 in conflict · 0 waiting

The agent does not decide what is a finding. Each observation says what the code does, what the rules say and what it changes, measured. The team decides.

## By effect

| Effect | Observations |
|---|---|
| Changes who gets a seat | 7 |
| No effect on the list | 1 |
| Missing information | 2 |
| Clarity | 1 |

## Observations

### OBS-01 · Changes who gets a seat · ELI-01 (§2.1)

- **Where:** 01_eligibility.R:31
- **What the code does:** Excludes applicants whose age on 2026-09-30 is over 29. Applicants aged 29 stay in.
- **What the rules say:** §2.1: applicants must be under 29 years old on the closing date. The catalog reads this as 28 at most.
- **Why it is flagged:** The code's age limit is one year higher than the catalog's.
- **Effect:** T-ELI-01: 7 qualified applicants are aged 29. SIM-01: 7 fewer qualify, 3 gain a seat and 3 lose one, 305 change place. Draw numbers follow list order, so removing applicants also moves other applicants' draw numbers; the seat and rank counts include that.
- **Agent's proposal:** Fix: exclude applicants aged 29 or more.
- **Team:** decided: reviewer-a: Finding (§2.1 says under 29); reviewer-b: Finding (Applicants aged 29 must not qualify)

### OBS-02 · Changes who gets a seat · ELI-02 (§2.2)

- **Where:** 01_eligibility.R:32
- **What the code does:** Accepts the Residents Registry status "resident" and also "pending".
- **What the rules say:** §2.2: only the status "resident" counts.
- **Why it is flagged:** The code accepts one status more than the rule names.
- **Effect:** T-ELI-02: 13 qualified applicants have status "pending". SIM-02: 13 fewer qualify, 3 gain a seat and 3 lose one, 310 change place. The seat and rank counts include the shift in draw numbers.
- **Agent's proposal:** Fix: accept only "resident".
- **Team:** decided: reviewer-a: Finding (Only «resident» counts in §2.2); reviewer-b: Finding (Pending is not resident)

### OBS-03 · Changes who gets a seat · ELI-05 (§2.5)

- **Where:** 01_eligibility.R:36-38
- **What the code does:** Excludes two applicants named by ID in the script, with the reason "manual". The comment says they were removed after the office's email of 2 October.
- **What the rules say:** §2.5: an applicant who meets 2.1 to 2.4 qualifies; no other reason excludes an applicant.
- **Why it is flagged:** An exclusion written by hand that none of §2.1 to §2.4 gives. The email it cites is not among the files the code reads.
- **Effect:** T-ELI-05: 2 applicants excluded as "manual". SIM-03: 2 more qualify, 2 gain a seat and 2 lose one, 286 change place. The seat and rank counts include the shift in draw numbers.
- **Agent's proposal:** Remove the exclusion, or show which of §2.1 to §2.4 the email refers to and apply it from the data.
- **Team:** decided: reviewer-a: Finding (No section of the rules supports the exclusion); reviewer-b: Finding (The email is not a ground in §2.5)

### OBS-04 · Changes who gets a seat · SCO-02 (§3.2)

- **Where:** 02_scoring.R:14-18
- **What the code does:** Gives 30, 20, 15 and 0 points to income groups 1 to 4, and 0 with no record.
- **What the rules say:** §3.2: group 1 gets 30, group 2 gets 20, group 3 gets 10, group 4 gets 0; no record gets 0.
- **Why it is flagged:** Group 3 gets 15 points in the code and 10 in the rules.
- **Effect:** T-SCO-02: 50 qualified applicants in group 3 have 15 points. SIM-04: 5 gain a seat and 5 lose one, 297 change place. Qualification does not change.
- **Agent's proposal:** Fix: 10 points for group 3.
- **Team:** decided: reviewer-a: Finding (Group 3 gets 10 points in §3.2); reviewer-b: Finding (Points must follow §3.2)

### OBS-05 · Changes who gets a seat · ORD-02 (§4.2)

- **Where:** 03_ranking.R:13
- **What the code does:** Orders by total and then by the random draw. It does not use income group or application time.
- **What the rules say:** §4.2: ties go first to the lower income group (no record after group 4), then to the earlier application time, then to a random draw.
- **Why it is flagged:** The first two tie-break keys of §4.2 are not applied.
- **Effect:** T-ORD-02: 323 applicants are in 56 groups of tied totals; 53 groups are in another order and 260 applicants in another place. SIM-05: 3 gain a seat and 3 lose one, 260 change place.
- **Agent's proposal:** Fix: order by total, income group, application time and draw.
- **Team:** decided: reviewer-a: Finding (The tie-break order is part of §4.2); reviewer-b: Finding (§4.2 sets the order of the tie-break)

### OBS-06 · Changes who gets a seat · ORD-03 (§4.3)

- **Where:** 03_ranking.R:8-11 · 03_ranking.R:20-21
- **What the code does:** Takes the seed from the date of the run, gives one draw number to each qualified applicant, and logs the seed and date in output/run_info.csv. The logged seed is 20813, run date 2026-12-26.
- **What the rules say:** §4.3: the draw uses the published seed 20260930, one number per qualified applicant in the order of the applicant list, so anyone can repeat it.
- **Why it is flagged:** The seed is not the published one and changes with the day of the run. This run can be repeated with the logged seed (SIM-00), but not from the rules document alone.
- **Effect:** T-ORD-03: 0 of 330 draws match the published seed's; 330 match the logged seed's. SIM-06: 1 gains a seat and 1 loses one, 266 change place.
- **Agent's proposal:** Fix: set the seed to 20260930.
- **Team:** decided: reviewer-a: Finding (The draw must use the published seed); reviewer-b: Finding (Anyone must be able to repeat the draw from §4.3)

### OBS-07 · Changes who gets a seat · ASG-01 (§5.1)

- **Where:** 04_assignment.R:6
- **What the code does:** Sets 12 seats for accounting; nursing 15, software 20 and civil 15.
- **What the rules say:** §5.1: accounting has 10 seats; 60 seats in total. The introduction also says 60 scholarships.
- **Why it is flagged:** The code gives accounting two seats more, 62 in total.
- **Effect:** T-ASG-01: accounting has 12 seats assigned against 10. SIM-07: 0 gain a seat and 2 lose one; qualification and ranking do not change.
- **Agent's proposal:** Fix: 10 seats for accounting.
- **Team:** decided: reviewer-a: Finding (The call has 60 seats); reviewer-b: Finding (Accounting has 10 seats)

### OBS-08 · No effect on the list · ELI-03 (§2.3)

- **Where:** 01_eligibility.R:20-22 · 01_eligibility.R:33
- **What the code does:** Takes the highest score with max() and does not skip empty values. If one of an applicant's scores is empty or not a number, the best score is empty and the applicant is excluded as "no test score".
- **What the rules say:** §2.3: at least one score is needed; when there are several, the highest one counts. It does not mention empty values.
- **Why it is flagged:** An applicant with a valid score and an empty one would be excluded by the code.
- **Effect:** SIM-00: the replica skips empty scores and still reproduces the R output exactly, so nobody's qualification differs for this today. T-ELI-03: 0 cases among the qualified.
- **Agent's proposal:** Skip empty values when taking the highest score.
- **Team:** conflict: reviewer-a: Finding (Fix it before the next call); reviewer-b: Not a finding (No applicant has an empty score; nothing changes today)

### OBS-09 · Missing information · ELI-02 (§2.2)

- **Where:** 01_eligibility.R:16-17
- **What the code does:** When the Residents Registry has several records for one ID number, keeps the first one in the file and drops the others, without a message.
- **What the rules say:** §2.2: the Residents Registry confirms residency. It does not say which record counts when there are several.
- **Why it is flagged:** The status used depends on the order of the rows in the file.
- **Effect:** Not measured. No test counts repeated records, and the replica keeps the first record too and has no other reading. Measuring it needs a rule for which record is current and the data to apply it.
- **Agent's proposal:** Decide which record counts under §2.2, and ask for the number of IDs whose records differ in status.
- **Team:** decided: reviewer-a: Finding (We need a rule for repeated records); reviewer-b: Finding (The registry must say which record is current)

### OBS-10 · Missing information · SCO-03 (§3.3)

- **Where:** 02_scoring.R:7 · 02_scoring.R:20-22
- **What the code does:** Takes the district for the priority points from the applicant list. The scripts read no district from a registry.
- **What the rules say:** §3.3: applicants who live in East Bank, Old Mill or South Field get 10 points. It does not name the source of the district.
- **Why it is flagged:** §2.2 has the Residents Registry confirm that an applicant lives in the city; the district is taken from the applicant list.
- **Effect:** Not measured: the review has no confirmed district to compare with. T-SCO-03 shows 0 differences between the points and the district the run used.
- **Agent's proposal:** Decide the source of the district under §3.3.
- **Team:** decided: reviewer-a: Not a finding (The application form is the call's source for districts); reviewer-b: Not a finding (The district comes from the application)

### OBS-11 · Clarity · no rule

- **Where:** 02_scoring.R:26-29
- **What the code does:** Defines old_score(), the formula of the 2025 call. No script calls it.
- **What the rules say:** §3 gives the points for this call. It has no such formula.
- **Why it is flagged:** Unused code from an earlier call.
- **Effect:** No script calls it. SIM-00 reproduces the output without it.
- **Agent's proposal:** Remove it.
- **Team:** decided: reviewer-a: Finding (Remove it before the code is published); reviewer-b: Finding (Dead code makes the review harder)

## Rules

14 rules: 5 without observations, 9 with observations. The full matrix is in matrix.csv.

## Questions for the team

# Questions for the team

## 1. Which record counts when a registry has several for one ID? (§2.2, §2.4, §3.2)

The rules name the registry, not the record.

- Residents Registry: the code keeps the first row in the file (`01_eligibility.R:16-17`, OBS-09).
- Migration Office and Social Benefits Registry: the code also takes the first match (`01_eligibility.R:25`, `02_scoring.R:8`).

Possible readings: the first row, the most recent one, or any row that qualifies. The choice can change who qualifies (§2.2, §2.4) or the income points (§3.2). It was not measured.

## 2. Where does the district come from? (§3.3)

- Reading A: the district the applicant list holds. This is what the code does.
- Reading B: a district confirmed by the Residents Registry, as residency is in §2.2.

Reading B needs confirmed districts. The review has none to compare with (OBS-10).

## 3. Is there a ground for the exclusions of 2 October? (§2.5)

The code cites an email from the office (`01_eligibility.R:36-38`, OBS-03).

- If the email reports a failure of §2.1 to §2.4, the data or the code should show which one.
- If it gives another reason, §2.5 says it does not exclude. SIM-03: 2 more qualify, 2 gain a seat and 2 lose one.

## 4. Which random generator does the published draw use? (§4.3)

§4.3 gives the seed and the order of the list. It does not name the software or the generator. The same seed gives other numbers in another generator. The review repeats the draw with R's `set.seed` and `runif` (OBS-06, T-ORD-03). Consider naming it in the rules.

## 5. What happens to a seat a program cannot fill? (§5.1, §5.2)

The document does not say. The code leaves it empty and moves nothing between programs (`04_assignment.R:9-12`). In this run each program has as many seats assigned as the code allows (T-ASG-01).

## Catalog

No difference was found between the catalog's rules and the rules document.
