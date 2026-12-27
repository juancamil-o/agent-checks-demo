# Step 3: one ranking for everyone who qualifies.
scores     <- read.csv("output/scores.csv", colClasses = "character")
applicants <- read.csv("input/applicants.csv", colClasses = "character")

scores$total <- as.numeric(scores$total)
scores$program <- applicants$program[match(scores$applicant_id, applicants$applicant_id)]

# Random number to break ties
seed <- as.integer(Sys.Date())
set.seed(seed)
scores$draw <- runif(nrow(scores))

ranking <- scores[order(-scores$total, scores$draw), ]
ranking$rank <- seq_len(nrow(ranking))

write.csv(
  ranking[, c("applicant_id", "program", "total", "draw", "rank")],
  "output/ranking.csv", row.names = FALSE
)
write.csv(data.frame(seed = seed, run_date = as.character(Sys.Date())),
          "output/run_info.csv", row.names = FALSE)
