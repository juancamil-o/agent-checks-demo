# Inventory · code version `74303a76`

The version is a hash of every R script, so a new delivery of the code gets a new version.

| Script | Lines | SHA-256 | Reads | Writes |
|---|---|---|---|---|
| 01_eligibility.R | 47 | `8eaa59e97f89` | input/applicants.csv, input/residents.csv, input/tests.csv, input/migration.csv | output/eligibility.csv |
| 02_scoring.R | 35 | `57cae3a6df63` | output/eligibility.csv, input/applicants.csv, input/benefits.csv | output/scores.csv |
| 03_ranking.R | 21 | `f6a658639f90` | output/scores.csv, input/applicants.csv | output/ranking.csv, output/run_info.csv |
| 04_assignment.R | 17 | `ac1c395820b0` | output/ranking.csv | output/assignment.csv |
| run_all.R | 6 | `32ef5894608e` | 01_eligibility.R, 02_scoring.R, 03_ranking.R, 04_assignment.R | – |

Every file the code names exists.
