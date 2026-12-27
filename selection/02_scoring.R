# Step 2: points for each applicant who qualifies.
eligibility <- read.csv("output/eligibility.csv", colClasses = "character")
applicants  <- read.csv("input/applicants.csv", colClasses = "character")
benefits    <- read.csv("input/benefits.csv", colClasses = "character")

q <- eligibility[eligibility$qualifies == "TRUE", ]
q$district <- applicants$district[match(q$applicant_id, applicants$applicant_id)]
q$income_group <- as.integer(benefits$income_group[match(q$id_number, benefits$id_number)])

# Test: up to 60 points, rounded to whole points
q$test_points <- round(as.numeric(q$best_score) / 500 * 60)

# Income: the lower the group, the more points. No record in the registry: 0
income_points <- function(group) {
  points <- ifelse(group == 1, 30, ifelse(group == 2, 20, ifelse(group == 3, 15, 0)))
  ifelse(is.na(group), 0, points)
}
q$income_points <- income_points(q$income_group)

# Priority districts: 10 points
priority_districts <- c("East Bank", "Old Mill", "South Field")
q$district_points <- ifelse(q$district %in% priority_districts, 10, 0)

q$total <- q$test_points + q$income_points + q$district_points

# Formula used in the 2025 call
old_score <- function(score, group) {
  score / 10 + ifelse(group <= 2, 25, 0)
}

write.csv(
  q[, c("applicant_id", "income_group", "district", "test_points",
        "income_points", "district_points", "total")],
  "output/scores.csv", row.names = FALSE, na = ""
)
