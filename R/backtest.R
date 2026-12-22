# backtest.R — R 獨立實作：蒙地卡羅超支預測與回測，用來交叉檢核 Python 的結果。
# 只用 base R，不需要安裝任何套件。
#
# 執行（在專案根目錄）：
#   Rscript R/backtest.R
# 輸入：data/processed/daily.csv（由 python/01_clean.py 產生）
# 輸出：output/r_backtest_summary.csv
#       output/r_vs_python.csv   與 Python 結果的比較（需先跑 python/02_backtest.py）
#
# 注意：R 和 Python 的亂數產生器不同，同一個種子也不會得到相同的隨機序列，
# 所以兩邊的機率只會「差不多」，比較時用容差判斷（見檔案最後）。
setwd("C:/115-1_StatSoft_G21")
source("R/check.R")
source("R/backtest.R")
set.seed(20251203)
MIN_TRAIN_MONTHS <- 4
CHECKPOINTS <- c(5, 10, 15, 20)
MULTIPLIERS <- c(1.0, 1.2)
N_SIMS <- 5000

# ---- 核心函數 ---------------------------------------------------------------
simulate_month <- function(pool_total, budget, days_in_month, spent_by_day = numeric(0),
                           n_sims = 5000) {
  stopifnot(budget > 0, length(pool_total) > 0, all(pool_total >= 0),
            length(spent_by_day) <= days_in_month)
  remaining <- days_in_month - length(spent_by_day)
  future <- matrix(sample(pool_total, n_sims * remaining, replace = TRUE),
                   nrow = n_sims, ncol = remaining)
  totals <- sum(spent_by_day) + rowSums(future)
  list(p_exceed = mean(totals > budget), totals = totals)
}

linear_forecast <- function(spent_by_day, days_in_month) {
  stopifnot(length(spent_by_day) > 0)
  sum(spent_by_day) / length(spent_by_day) * days_in_month
}

brier <- function(p, y) mean((p - y)^2)

# ---- 已知答案測試（不通過就停止）-------------------------------------------
# 1) 每天固定花 10、預算 299、30 天 → 必定超支（300 > 299）
stopifnot(simulate_month(rep(10, 5), 299, 30, n_sims = 200)$p_exceed == 1)
# 2) 預算 300 → 剛好用完但沒有「超過」→ 機率 0
stopifnot(simulate_month(rep(10, 5), 300, 30, n_sims = 200)$p_exceed == 0)
# 3) 每天 0 或 20 各半，30 天、預算 300（= 期望值）→ 超支機率 = P(Bin(30,.5) > 15) ≈ 0.428
p_theory <- 1 - pbinom(15, 30, 0.5)
p_sim <- simulate_month(c(0, 20), 300, 30, n_sims = 40000)$p_exceed
stopifnot(abs(p_sim - p_theory) < 0.015)
# 4) 線性外推：前 10 天共花 100、30 天 → 300
stopifnot(linear_forecast(rep(10, 10), 30) == 300)
cat(sprintf("已知答案測試通過（理論 %.4f，模擬 %.4f）\n", p_theory, p_sim))

# ---- 回測 -------------------------------------------------------------------
daily <- read.csv("data/processed/daily.csv", stringsAsFactors = FALSE)
daily$date <- as.Date(daily$date)
rows <- list()
for (src in sort(unique(daily$source))) {
  d <- daily[daily$source == src, ]
  months <- sort(unique(d$month))
  monthly_total <- tapply(d$total, d$month, sum)
  for (i in seq(MIN_TRAIN_MONTHS + 1, length(months))) {
    train_m <- months[1:(i - 1)]
    test <- d[d$month == months[i], ]
    test <- test[order(test$date), ]
    pool <- d$total[d$month %in% train_m]
    D <- test$days_in_month[1]
    actual <- sum(test$total)
    for (mult in MULTIPLIERS) {
      budget <- median(monthly_total[train_m]) * mult
      y <- as.integer(actual > budget)
      base_rate <- mean(monthly_total[train_m] > budget)
      for (t in CHECKPOINTS) {
        so_far <- test$total[1:t]
        sim <- simulate_month(pool, budget, D, so_far, N_SIMS)
        rows[[length(rows) + 1]] <- data.frame(
          source = src, test_month = months[i], multiplier = mult, checkpoint_day = t,
          exceeded = y, p_base_rate = base_rate,
          p_linear = as.numeric(linear_forecast(so_far, D) > budget),
          p_mc = sim$p_exceed)
      }
    }
  }
}
bt <- do.call(rbind, rows)

summarise_group <- function(g) {
  data.frame(n_months = nrow(g), exceed_rate = mean(g$exceeded),
             brier_base_rate = brier(g$p_base_rate, g$exceeded),
             brier_linear = brier(g$p_linear, g$exceeded),
             brier_mc = brier(g$p_mc, g$exceeded))
}
keys <- unique(bt[, c("multiplier", "checkpoint_day")])
out <- list()
for (k in seq_len(nrow(keys))) {
  g <- bt[bt$multiplier == keys$multiplier[k] & bt$checkpoint_day == keys$checkpoint_day[k], ]
  for (src in c(sort(unique(g$source)), "ALL")) {
    gg <- if (src == "ALL") g else g[g$source == src, ]
    out[[length(out) + 1]] <- cbind(keys[k, ], source = src, summarise_group(gg))
  }
}
summary_r <- do.call(rbind, out)
dir.create("output", showWarnings = FALSE)
write.csv(summary_r, "output/r_backtest_summary.csv", row.names = FALSE)
print(summary_r[summary_r$source == "ALL", ], row.names = FALSE, digits = 3)

# ---- 與 Python 比較 ----------------------------------------------------------
# 基準方法是確定性的，兩邊應完全相同；蒙地卡羅的 Brier 只受模擬誤差影響，容差設 0.01。
py_file <- "output/backtest_summary.csv"
if (file.exists(py_file)) {
  py <- read.csv(py_file)
  m <- merge(summary_r, py, by = c("multiplier", "checkpoint_day", "source"),
             suffixes = c("_r", "_py"))
  m$diff_linear <- m$brier_linear_r - m$brier_linear_py
  m$diff_base <- m$brier_base_rate_r - m$brier_base_rate_py
  m$diff_mc <- m$brier_mc_r - m$brier_mc_py
  m$pass <- abs(m$diff_linear) < 1e-9 & abs(m$diff_base) < 1e-9 & abs(m$diff_mc) < 0.01
  write.csv(m[, c("multiplier", "checkpoint_day", "source", "brier_mc_r", "brier_mc_py",
                  "diff_mc", "diff_linear", "diff_base", "pass")],
            "output/r_vs_python.csv", row.names = FALSE)
  cat(sprintf("\nR vs Python：%d / %d 組通過容差\n", sum(m$pass), nrow(m)))
  if (!all(m$pass)) print(m[!m$pass, c("multiplier", "checkpoint_day", "source", "diff_mc")])
} else {
  cat("\n找不到 output/backtest_summary.csv，請先執行 python/02_backtest.py 再比較\n")
}
