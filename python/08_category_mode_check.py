"""08_category_mode_check.py — 檢查「類別金額模式」：留一個來源驗證。

計算機改成「使用者輸入各類別金額」之後，抽樣的資料來自四份資料的混合，不再是使用者自己的歷史。
所以要另外檢查：用「其他三份資料」的類別日支出，換算成某人的各類別金額後，能不能預測他的月底超支？
  使用者金額 = 該來源訓練月份的各類別平均月支出（理想情況）
  其他來源的參考平均與抽樣池均按每個測試月 cutoff 截斷，嚴禁使用未來資料。
輸出：output/improved/category_mode_loso.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from budget_sim import forecast

ROOT = Path(__file__).resolve().parents[1]
dc = pd.read_csv(ROOT / "data/processed/daily_category.csv", parse_dates=["date"])
CATS = [c for c in dc.columns if c not in ("source", "date", "month")]


def eligible_donor_data(data: pd.DataFrame, target_source: str, test_month: str) -> pd.DataFrame:
    """Return other-source observations strictly before the first day of test_month."""
    cutoff = pd.Period(str(test_month), freq="M").start_time
    return data[(data.source != target_source) & (data.date < cutoff)].copy()


def run(n: int = 2000) -> pd.DataFrame:
    rows = []
    for s, d in dc.groupby("source"):
        months = sorted(d.month.unique())
        mt = d.groupby("month")[CATS].sum()
        totals = mt.sum(axis=1)
        for i in range(4, len(months)):
            test = d[d.month == months[i]].sort_values("date")
            # 嚴格限制其他來源資料只能來自測試月開始前，避免同月或未來資料洩漏。
            eligible = eligible_donor_data(dc, s, months[i])
            if eligible.empty:
                continue
            # 類別參考平均數與抽樣池都只使用 cutoff 之前的資料。
            mu = eligible.groupby(["source", "month"])[CATS].sum().groupby(level=0).mean().mean()
            a = mt.loc[months[:i]].mean()                              # 目標來源自己的歷史平均類別金額
            k = (a / mu.replace(0, np.nan)).fillna(0)                  # 與計算機相同的換算係數
            hist = pd.DataFrame({"date": eligible.date, "month": eligible.source.astype(str) + eligible.month.astype(str),
                                 "total": (eligible[CATS] * k).sum(axis=1)})
            budget = totals[months[:i]].median()
            daily_total = test[CATS].sum(axis=1).to_numpy()
            y = int(totals[months[i]] > budget)
            base = float((totals[months[:i]] > budget).mean())
            for t in (5, 10, 15, 20):
                p = forecast(hist, budget, test.date.iloc[0], daily_total[:t], "month", None, n,
                             np.random.default_rng([20251203, ord(s), i, t]))["p"]
                rows.append(dict(source=s, month=months[i], day=t, y=y, p=p, base=base))
    r = pd.DataFrame(rows)
    r["brier_category_mode"] = (r.p - r.y) ** 2
    r["brier_base_rate"] = (r.base - r.y) ** 2
    return r


if __name__ == "__main__":
    r = run()
    out = r.groupby("day")[["brier_category_mode", "brier_base_rate"]].mean()
    own = pd.read_csv(ROOT / "output/improved/brier_all.csv", index_col=0)
    out["brier_own_history"] = [own.loc["mc_month_all", str(t)] for t in out.index]    # 用自己歷史（06 的結果）
    out.round(3).to_csv(ROOT / "output/improved/category_mode_loso.csv")
    r.groupby("source")[["brier_category_mode", "brier_base_rate"]].mean().round(3).to_csv(ROOT / "output/improved/category_mode_loso_by_source.csv")
    print(out.round(3)); print(r.groupby("source")[["brier_category_mode", "brier_base_rate"]].mean().round(3))
