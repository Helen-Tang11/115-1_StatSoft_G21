"""06_improved_analysis.py — 第二版分析：回測、情境、外部對照（主計總處）。

輸出（output/improved/）：
  models.csv / brier_all.csv / brier_by_source.csv   各方法的 Brier 與 90% 區間涵蓋率
  *_dedup.csv                                         刪除「同日同類別同金額」列後重跑（重複交易敏感度）
  scenarios.csv                                       少花 10%、每日上限（只遵守一半）、類別別減少
  taiwan_benchmark_1person.csv / benchmark_food_share.csv   主計總處 114 年一人戶消費結構（合理性參考，不是驗證）
執行：python python/06_improved_analysis.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import improved_backtest as backtest
from budget_sim import forecast

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "improved"


def evaluate(daily, tag):
    res = backtest.run(daily)
    # 逐月抽樣 90% 預測區間涵蓋率：分別依預算倍數、預測日及資料來源輸出。
    coverage = res[res.model == "mc_month_all"].copy()
    coverage.groupby(["mult", "day"]).covered.agg(n="count", coverage90="mean").reset_index().to_csv(
        OUT / "coverage90_by_condition.csv", index=False)
    coverage.groupby(["source", "mult", "day"]).covered.agg(n="count", coverage90="mean").reset_index().to_csv(
        OUT / "coverage90_by_source_condition.csv", index=False)
    coverage.pivot_table(index="mult", columns="day", values="covered", aggfunc="mean").round(3).to_csv(
        OUT / "coverage90_by_condition_wide.csv")
    coverage.pivot_table(index=["source", "mult"], columns="day", values="covered", aggfunc="mean").round(3).to_csv(
        OUT / "coverage90_by_source_condition_wide.csv")
    g = res[res.mult == 1.0]                              # 預算 = 中位數（1.0 倍）
    g.groupby(["model", "day"]).brier.mean().unstack().round(3).to_csv(OUT / f"brier_all{tag}.csv")
    g.groupby(["model", "source"]).brier.mean().unstack().round(3).to_csv(OUT / f"brier_by_source{tag}.csv")
    res.groupby("model").agg(brier=("brier", "mean"), coverage90=("covered", "mean")).sort_values("brier").round(3).to_csv(OUT / f"models{tag}.csv")
    return res


def scenarios(daily, tx):
    """每份資料各自計算：把「少花」換成每日支出的減量，再用同一個模擬器算超支機率與延後天數。
    delay_days_all = 全部模擬的平均延後天數；delay_days_if_over = 只看原本會超支的模擬（兩者都報，避免誤解，問題 19）。"""
    rows = []
    for src, d in daily.groupby("source"):
        budget = d.groupby("month").total.sum().median()
        t = tx[(tx.source == src) & (tx.group == "nonessential")]
        key = "detail" if src == "C" else "category_raw"
        def per_day(sub):
            return d.date.map(sub.groupby("date").amount.sum()).fillna(0).to_numpy()
        non = d.nonessential.to_numpy()
        month_cat = t.pivot_table(index="month", columns=key, values="amount", aggfunc="sum", fill_value=0)
        total = d.groupby("month").total.sum()
        top3 = month_cat.apply(lambda c: c.reindex(total.index, fill_value=0).cov(total)).nlargest(3).index
        eating = t[t.category_raw.isin(["Restuarant", "Coffe", "Cafe", "Restaurant", "Coffee"])]
        share = month_cat.apply(lambda c: c.reindex(total.index, fill_value=0).cov(total))
        full = d.groupby("month").total.sum().var()
        (share[top3] / full).round(3).rename("share_of_total_variance").to_csv(OUT / f"top3_variance_{src}.csv")
        cap = budget / 30 * 0.5       # 每日非必要上限 = 日均預算的一半
        plans = {"no change": 0 * non, "all nonessential -10%": 0.1 * non,
                 "top-3 variance categories -20%": 0.2 * per_day(t[t[key].isin(top3)]),
                 "daily cap, fully obeyed": np.maximum(non - cap, 0),
                 "daily cap, half obeyed": 0.5 * np.maximum(non - cap, 0)}   # 只遵守一半：較貼近現實（問題 11）
        if len(eating):
            plans["restaurants and coffee -20%"] = 0.2 * per_day(eating)
        base = None
        for name, saving in plans.items():
            h = d.assign(total=d.total - saving)
            r = forecast(h, budget, "2027-04-01", n=20000, rng=np.random.default_rng([1, ord(src)]))
            day = np.where(np.isnan(r["depletion"]), 31, r["depletion"])
            base = (r["p"], day, ~np.isnan(r["depletion"])) if base is None else base
            delay = day - base[1]
            rows.append(dict(source=src, plan=name, p_exceed=r["p"], change=r["p"] - base[0],
                             delay_days_all=delay.mean(),
                             delay_days_if_over=delay[base[2]].mean() if base[2].any() else 0))
    pd.DataFrame(rows).round(3).to_csv(OUT / "scenarios.csv", index=False)

def benchmark():
    """主計總處 114 年家庭收支調查，一人戶消費結構：只做合理性參考，不能當作預測的測試資料（沒有每日資料）。"""
    t = pd.read_excel(ROOT / "data/benchmark/taiwan_table1.xlsx", header=None)
    rows = []
    start = next(i for i in t.index if str(t.at[i, 0]).startswith("四、消費支出"))
    for _, r in t.loc[start + 1:].iterrows():
        label = str(r[0]).strip()
        head = label.split(".")[0]
        if head.isdigit() and 1 <= int(head) <= 13:
            rows.append(dict(category=label, annual_twd=float(r[2])))
    b = pd.DataFrame(rows).drop_duplicates("category")
    b["share"] = (b.annual_twd / b.annual_twd.sum()).round(3)
    b["monthly_twd"] = (b.annual_twd / 12).round()
    b.to_csv(OUT / "taiwan_benchmark_1person.csv", index=False)
    food = float(b[b.category.str.match(r"^(1\.食品|11\.餐廳)")].share.sum())
    tx = pd.read_csv(ROOT / "data/processed/transactions.csv")
    tx = tx[tx.group.isin(["essential", "nonessential", "fixed"])]
    names = ["Market", "Business lunch", "Restuarant", "Coffe", "Food", "Cafe", "Groceries", "Restaurant", "Coffee"]
    rows = [dict(source="Taiwan 2025, 1 person", food_and_eating_out_share=food)]
    for src in "ABD":
        g = tx[tx.source == src]
        rows.append(dict(source=src, food_and_eating_out_share=g[g.category_raw.isin(names)].amount.sum() / g.amount.sum()))
    pd.DataFrame(rows).round(3).to_csv(OUT / "benchmark_food_share.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False))

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "fig").mkdir(parents=True, exist_ok=True)   # 全新環境重跑時 fig/ 不存在
    daily = pd.read_csv(ROOT / "data/processed/daily.csv", parse_dates=["date"])
    tx = pd.read_csv(ROOT / "data/processed/transactions.csv", parse_dates=["date"])
    res = evaluate(daily, "")
    for f in ("models.csv", "brier_all.csv", "brier_by_source.csv"):
        print(f); print(pd.read_csv(OUT / f).to_string(index=False))
    rows = []
    for a, b in (("mc_month_all", "base_rate"), ("mc_month_all", "linear_prob"), ("mc_auto", "mc_iid_all")):
        est = backtest.block_ci(res[res.mult == 1], a, b)
        rows.append(dict(a=a, b=b, diff=est[0], lo=est[1], hi=est[2]))
    pd.DataFrame(rows).round(3).to_csv(OUT / "block_ci.csv", index=False); print(pd.DataFrame(rows).round(3))
    # 重複交易敏感度：刪掉「同來源、同日、同類別、同金額」的列再重跑
    dd = tx[tx.group.isin(["essential", "nonessential"])].drop_duplicates(["source", "date", "category_raw", "amount"])
    s = dd.groupby(["source", "date"]).amount.sum()
    evaluate(daily.assign(total=[s.get((r.source, r.date), 0.0) for r in daily.itertuples()]), "_dedup")
    scenarios(daily, tx); print(pd.read_csv(OUT / "scenarios.csv").to_string(index=False))
    benchmark()
