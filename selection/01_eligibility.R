# Step 1: who qualifies.
closing_date <- as.Date("2026-09-30")

applicants <- read.csv("input/applicants.csv", colClasses = "character")
residents  <- read.csv("input/residents.csv", colClasses = "character")
tests      <- read.csv("input/tests.csv", colClasses = "character")
migration  <- read.csv("input/migration.csv", colClasses = "character")

# Age in whole years on the closing date
birth <- as.Date(applicants$birth_date)
years <- as.integer(format(closing_date, "%Y")) - as.integer(format(birth, "%Y"))
had_birthday <- format(birth, "%m-%d") <= format(closing_date, "%m-%d")
applicants$age_at_close <- ifelse(had_birthday, years, years - 1)

# Residency status, from the Residents Registry
residents <- residents[!duplicated(residents$id_number), ]
applicants$resident_status <- residents$resident_status[match(applicants$id_number, residents$id_number)]

# Best test score, from the National Testing Board
tests$score <- as.numeric(tests$score)
best <- tapply(tests$score, tests$id_number, max)
applicants$best_score <- as.numeric(best[applicants$id_number])

# Migration status, only for foreign IDs and passports
applicants$migration_status <- migration$migration_status[match(applicants$id_number, migration$id_number)]
foreign <- applicants$id_type %in% c("FID", "PP")

reason <- rep("", nrow(applicants))
first_reason <- function(reason, fails, label) ifelse(fails & reason == "", label, reason)

reason <- first_reason(reason, applicants$age_at_close > 29, "age")
reason <- first_reason(reason, !(applicants$resident_status %in% c("resident", "pending")), "residency")
reason <- first_reason(reason, is.na(applicants$best_score), "no test score")
reason <- first_reason(reason, foreign & !(applicants$migration_status %in% "regular"), "migration status")

# Removed after the office's email of 2 October
manual_exclusions <- c("A0123", "A0311")
reason <- first_reason(reason, applicants$applicant_id %in% manual_exclusions, "manual")

applicants$qualifies <- reason == ""
applicants$reason <- reason

write.csv(
  applicants[, c("applicant_id", "id_number", "age_at_close", "resident_status",
                 "best_score", "migration_status", "qualifies", "reason")],
  "output/eligibility.csv", row.names = FALSE, na = ""
)
