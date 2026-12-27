# Step 4: seats, in ranking order, inside each program.
ranking <- read.csv("output/ranking.csv", colClasses = "character")
ranking$rank <- as.integer(ranking$rank)
ranking <- ranking[order(ranking$rank), ]

seats <- c(nursing = 15, software = 20, accounting = 12, civil = 15)

ranking$seat <- FALSE
for (program in names(seats)) {
  rows <- which(ranking$program == program)
  ranking$seat[head(rows, seats[[program]])] <- TRUE
}

write.csv(
  ranking[ranking$seat, c("applicant_id", "program", "rank")],
  "output/assignment.csv", row.names = FALSE
)
