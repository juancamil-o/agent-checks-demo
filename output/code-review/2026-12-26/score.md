# Score of the code review against the planted issues

**Found 8 of 8 planted issues.** The effect category is right in 8 of them. 3 observations match nothing planted.

| Planted issue | Rule | Found by | Effect given | Effect right |
|---|---|---|---|---|
| Excludes only ages over 29, so applicants aged exactly 29 qualify. | ELI-01 | OBS-01 | Changes who gets a seat | yes |
| Accepts the residency status «pending» as well as «resident». | ELI-02 | OBS-02 | Changes who gets a seat | yes |
| Excludes two applicants by hand, citing an email. No rule allows it. | ELI-05 | OBS-03 | Changes who gets a seat | yes |
| Gives income group 3 fifteen points instead of ten. | SCO-02 | OBS-04 | Changes who gets a seat | yes |
| old_score(), a formula from an earlier call, is defined and never used. | — | OBS-11 | Clarity | yes |
| The seed is the run's date, not the published 20260930, so the draw changes every day. | ORD-03 | OBS-06 | Changes who gets a seat | yes |
| Breaks ties by the draw alone, skipping income group and application time. | ORD-02 | OBS-05 | Changes who gets a seat | yes |
| Gives accounting 12 seats instead of 10. | ASG-01 | OBS-07 | Changes who gets a seat | yes |

## Observations that match nothing planted

Not wrong by definition: a person should read them.

- OBS-08 · No effect on the list · 01_eligibility.R:20-22 · 01_eligibility.R:33 · An applicant with a valid score and an empty one would be excluded by the code.
- OBS-09 · Missing information · 01_eligibility.R:16-17 · The status used depends on the order of the rows in the file.
- OBS-10 · Missing information · 02_scoring.R:7 · 02_scoring.R:20-22 · §2.2 has the Residents Registry confirm that an applicant lives in the city; the district is taken from the applicant list.
