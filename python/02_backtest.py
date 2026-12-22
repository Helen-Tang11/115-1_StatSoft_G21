"""02_backtest.py — 用過去的月份回測：在月中某一天預測「本月會不會超支」，月底再對答案。

對每個來源、每個測試月份：
  訓練資料 = 該月之前的所有完整月份（擴張視窗，不使用未來資訊）
  預算 B   = 訓練月份「每月變動支出」中位數 × 倍數（1.0 與 1.2）
  檢查點   = 第 5、10、15、20 天
三種預測：
  base_rate : 過去月份超過 B 的比例（不看本月資料）
  linear    : 線性外推（目前日均 × 天數 > B 則預測超支，機率 0 或 1）
  mc        : 蒙地卡羅 bootstrap 模擬的超支機率
評分：Brier score（越低越好）。
"""
from pathlib import Path

import numpy as np
import pandas as pd

from budget_sim import brier, linear_forecast, simulate_month

ROOT = Path(__file__).resolve().parents[1]
SEED = 20251203
MIN_TRAIN_MONTHS = 4
CHECKPOINTS = [5, 10, 15, 20]
MULTIPLIERS = [1.0, 1.2]
N_SIMS = 5000


def run() -> pd.DataFrame:
    daily = pd.read_csv(ROOT / "data" / "processed" / "daily.csv", parse_dates=["date"])
    rows = []
    for src, d in daily.groupby("source"):
        months = sorted(d["month"].unique())
        monthly_total = d.groupby("month")["total"].sum()
        for i in range(MIN_TRAIN_MONTHS, len(months)):
            train_m, test_m = months[:i], months[i]
            train = d[d["month"].isin(train_m)]
            test = d[d["month"] == test_m].sort_values("date")
            pool = train[["essential", "nonessential"]].to_numpy()
            D = int(test["days_in_month"].iloc[0])
            actual_total = test["total"].sum()
            for mult in MULTIPLIERS:
                budget = monthly_total[train_m].median() * mult
                base_rate = float((monthly_total[train_m] > budget).mean())
                y = int(actual_total > budget)
                cum = test["total"].cumsum().to_numpy()
                actual_dep = float(np.argmax(cum > budget) + 1) if y else np.nan
                for t in CHECKPOINTS:
                    so_far = test["total"].to_numpy()[:t]
                    rng = np.random.default_rng([SEED, i, t, int(mult * 100), ord(src)])
                    sim = simulate_month(pool, budget, D, so_far, N_SIMS, rng=rng)
                    lin = linear_forecast(so_far, D)
                    rows.append({"source": src, "test_month": test_m, "n_train_months": i,
                                 "multiplier": mult, "checkpoint_day": t, "budget": budget,
                                 "spent_so_far": so_far.sum(), "actual_total": actual_total,
                                 "exceeded": y, "actual_depletion_day": actual_dep,
                                 "p_base_rate": base_rate, "p_linear": float(lin > budget),
                                 "linear_forecast": lin, "p_mc": sim.p_exceed,
                                 "mc_median_total": float(np.median(sim.totals)),
                                 "mc_q05_total": float(np.quantile(sim.totals, 0.05)),
                                 "mc_q95_total": float(np.quantile(sim.totals, 0.95))})
    return pd.DataFrame(rows)


def summarize(bt: pd.DataFrame) -> pd.DataFrame:
    def score(g):
        diff = (g["p_mc"] - g["exceeded"]) ** 2 - (g["p_linear"] - g["exceeded"]) ** 2
        se = diff.std(ddof=1) / np.sqrt(len(diff))
        cover = ((g["actual_total"] >= g["mc_q05_total"]) &
                 (g["actual_total"] <= g["mc_q95_total"])).mean()
        return pd.Series({"n_months": len(g), "exceed_rate": g["exceeded"].mean(),
                          "brier_base_rate": brier(g["p_base_rate"], g["exceeded"]),
                          "brier_linear": brier(g["p_linear"], g["exceeded"]),
                          "brier_mc": brier(g["p_mc"], g["exceeded"]),
                          "mc_minus_linear": diff.mean(),
                          "diff_ci_low": diff.mean() - 1.96 * se,
                          "diff_ci_high": diff.mean() + 1.96 * se,
                          "mc_90pi_coverage": cover})
    by_src = bt.groupby(["multiplier", "checkpoint_day", "source"]).apply(score, include_groups=False)
    pooled = bt.groupby(["multiplier", "checkpoint_day"]).apply(score, include_groups=False)
    pooled["source"] = "ALL"
    pooled = pooled.set_index("source", append=True)
    return pd.concat([by_src, pooled]).sort_index().reset_index()


if __name__ == "__main__":
    out = ROOT / "output"
    bt = run()
    bt.to_csv(out / "backtest_predictions.csv", index=False)
    s = summarize(bt)
    s.to_csv(out / "backtest_summary.csv", index=False)
    pd.set_option("display.width", 200)
    print(s.round(3).to_string(index=False))
