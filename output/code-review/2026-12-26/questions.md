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
