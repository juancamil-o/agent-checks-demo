# Tests on the outputs

Each test counts people. It does not grade: «Has cases» says there is something to look at, not that something is wrong.

| Test | Rule | What it counts | Status | People |
|---|---|---|---|---|
| T-ELI-01 | ELI-01 | Qualified applicants over the age limit on the closing date | Has cases | 7 |
| T-ELI-02 | ELI-02 | Qualified applicants whose residency status is not «resident» | Has cases | 13 |
| T-ELI-03 | ELI-03 | Qualified applicants without a test score, or whose score is not their best | No cases | 0 |
| T-ELI-04 | ELI-04 | Qualified foreign IDs and passports without a regular migration status | No cases | 0 |
| T-ELI-05 | ELI-05 | Applicants excluded for a reason that no rule in 2.1 to 2.4 gives | Has cases | 2 |
| T-SCO-01 | SCO-01 | Test points different from score / 500 × 60, rounded | No cases | 0 |
| T-SCO-02 | SCO-02 | Income points different from the table in 3.2 | Has cases | 50 |
| T-SCO-03 | SCO-03 | District points different from 3.3 | No cases | 0 |
| T-SCO-04 | SCO-04 | Totals different from the sum of their three parts | No cases | 0 |
| T-ORD-01 | ORD-01 | Places where the total goes up as the rank goes down | No cases | 0 |
| T-ORD-02 | ORD-02 | Tied applicants in another order than 4.2 gives | Has cases | 260 |
| T-ORD-03 | ORD-03 | Draw numbers that do not come from the published seed | Has cases | 330 |
| T-ASG-01 | ASG-01 | Seats assigned beyond the seats in 5.1 | Has cases | 2 |
| T-ASG-02 | ASG-02 | Applicants without a seat while someone ranked below them in their program got one | No cases | 0 |
| T-REP-01 | — | Who changes if the rules run exactly as the catalog writes them | Has cases | 33 |

## T-ELI-01 · Qualified applicants over the age limit on the closing date

The catalog allows ages up to 28 on 2026-09-30.

| age on the closing date | qualified |
|---|---|
| 29 | 7 |

## T-ELI-02 · Qualified applicants whose residency status is not «resident»

| residency status | qualified |
|---|---|
| pending | 13 |

## T-ELI-03 · Qualified applicants without a test score, or whose score is not their best

|  | Value |
|---|---|
| qualified without a score | 0 |
| score is not their best | 0 |

## T-ELI-04 · Qualified foreign IDs and passports without a regular migration status

|  | Value |
|---|---|
| qualified foreign IDs and passports | 28 |
| without a regular status | 0 |

## T-ELI-05 · Applicants excluded for a reason that no rule in 2.1 to 2.4 gives

| reason in the output | rule | applicants |
|---|---|---|
| residency | ELI-02 | 36 |
| no test score | ELI-03 | 27 |
| age | ELI-01 | 4 |
| manual | none | 2 |
| migration status | ELI-04 | 1 |

## T-SCO-01 · Test points different from score / 500 × 60, rounded

|  | Value |
|---|---|
| qualified | 330 |
| different | 0 |

## T-SCO-02 · Income points different from the table in 3.2

| income group | points in 3.2 | points in the output | qualified |
|---|---|---|---|
| no record | 0 | 0 | 139 |
| 1 | 30 | 30 | 50 |
| 2 | 20 | 20 | 64 |
| 3 | 10 | 15 | 50 |
| 4 | 0 | 0 | 27 |

## T-SCO-03 · District points different from 3.3

|  | Value |
|---|---|
| qualified | 330 |
| different | 0 |

## T-SCO-04 · Totals different from the sum of their three parts

|  | Value |
|---|---|
| qualified | 330 |
| different | 0 |

## T-ORD-01 · Places where the total goes up as the rank goes down

|  | Value |
|---|---|
| ranked | 330 |
| places where the total goes up | 0 |

## T-ORD-02 · Tied applicants in another order than 4.2 gives

Uses the output's own draw as the last key, so it only looks at the order of the keys.

|  | Value |
|---|---|
| applicants in a tie | 323 |
| groups of tied totals | 56 |
| groups in another order | 53 |
| applicants in another place | 260 |

## T-ORD-03 · Draw numbers that do not come from the published seed

The draw is repeated in Python with R's own generator (checks/review/rrandom.py), so this needs no R.

|  | Value |
|---|---|
| qualified applicants | 330 |
| seed in 4.3 | 20260930 |
| seed logged by the run | 20813 |
| run date logged | 2026-12-26 |
| draws equal to the published seed's | 0 |
| draws equal to the logged seed's | 330 |

## T-ASG-01 · Seats assigned beyond the seats in 5.1

The people counted are the lowest ranked with a seat in each program over its limit.

| program | seats in 5.1 | seats assigned |
|---|---|---|
| nursing | 15 | 15 |
| software | 20 | 20 |
| accounting | 10 | 12 |
| civil | 15 | 15 |

## T-ASG-02 · Applicants without a seat while someone ranked below them in their program got one

|  | Value |
|---|---|
| qualified | 330 |
| skipped | 0 |

## T-REP-01 · Who changes if the rules run exactly as the catalog writes them

The replica (checks/review/replica.py) runs the catalog in Python. This test says how much changes, not why: the code reading and the simulations do.

|  | Value |
|---|---|
| would qualify only under the catalog | 2 |
| qualify only in the R output | 20 |
| would get a seat only under the catalog | 7 |
| have a seat only in the R output | 9 |
