# Independent base-R check of the month-by-month Monte Carlo and the past-rate baseline.
# 在專案根目錄執行：Rscript R/check.R（RStudio：先 setwd("專案根目錄")，再 source("R/check.R")）。需先跑過 run_all。
setwd("C:/115-1_StatSoft_G21")
source("R/check.R")
source("R/backtest.R")
set.seed(20251203); n <- 3000
d <- read.csv("data/processed/daily.csv")
res <- NULL
for (src in unique(d$source)) {
  s <- d[d$source == src, ]; s <- s[order(s$date), ]
  months <- sort(unique(s$month)); tot <- tapply(s$total, s$month, sum)
  for (i in 5:length(months)) {
    train <- s[s$month %in% months[1:(i - 1)], ]; test <- s[s$month == months[i], ]
    past <- as.numeric(tot[months[1:(i - 1)]]); budget <- median(past)
    y <- as.numeric(sum(test$total) > budget); g <- split(train$total, train$month)
    for (day in c(5, 10, 15, 20)) {
      rem <- nrow(test) - day; pick <- sample(length(g), n, TRUE); fut <- numeric(n)
      for (k in seq_along(g)) {
        idx <- which(pick == k)
        if (length(idx)) fut[idx] <- rowSums(matrix(sample(g[[k]], length(idx) * rem, TRUE), length(idx)))
      }
      p <- mean(sum(test$total[1:day]) + fut > budget)
      res <- rbind(res, data.frame(day = day, mc = (p - y)^2, base = (mean(past > budget) - y)^2))
    }
  }
}
r <- aggregate(cbind(mc, base) ~ day, res, mean)
py <- read.csv("output/improved/brier_all.csv", row.names = 1)
r$py_mc <- as.numeric(py["mc_month_all", ]); r$py_base <- as.numeric(py["base_rate", ])
r$pass <- abs(r$mc - r$py_mc) < 0.01 & abs(r$base - r$py_base) < 0.001
print(r); write.csv(r, "output/improved/r_vs_python.csv", row.names = FALSE)
writeLines(capture.output(sessionInfo()), "output/improved/R_sessionInfo.txt")
if (!all(r$pass)) stop("R 與 Python 的 Brier 差異超過容差")

