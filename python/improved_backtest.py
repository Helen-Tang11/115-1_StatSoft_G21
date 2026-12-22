"""improved_backtest.py — 第二版回測：滾動起點的時間序列交叉驗證。

每個預測只用「測試月份之前」的月份訓練（不偷看未來）。比較：
  base_rate   過去月份超過預算的比例
  linear_01   線性外推（原版基準，只輸出 0 或 1）
  linear_prob 線性外推的機率版（用常態近似，對基準公平）
  mc_<方式>_<視窗>  蒙地卡羅（4 種抽樣方式 × 3 種歷史長度）
  mc_auto     每個月份依「更早月份的表現」挑方法（檢查『挑方法』本身有沒有幫助）
"""
from math import erf, sqrt

import numpy as np
import pandas as pd

from budget_sim import METHODS, WINDOWS, forecast

SEED, MIN_TRAIN = 20251203, 4


def linear_probability(train, so_far, days, budget):
    """線性外推的機率版：預測月底總額 ~ 常態，標準差用訓練資料的日支出標準差 × sqrt(剩餘天數)。"""
    rem = days - len(so_far)
    mean = so_far.sum() + rem * so_far.mean()
    sd = train.total.std() * sqrt(rem)
    return float(mean > budget) if sd == 0 else 0.5 * (1 + erf((mean - budget) / (sd * sqrt(2))))


def run(daily: pd.DataFrame, n: int = 3000) -> pd.DataFrame:
    rows = []
    for src, d in daily.groupby("source"):
        months = sorted(d.month.unique())
        totals = d.groupby("month").total.sum()
        for i in range(MIN_TRAIN, len(months)):
            train = d[d.month.isin(months[:i])]          # 擴張視窗：只含測試月之前
            test = d[d.month == months[i]]
            for mult in (1.0, 1.2):                      # 預算 = 訓練月份中位數 × 倍數
                budget = totals[months[:i]].median() * mult
                y = int(test.total.sum() > budget)       # 月底對答案：1 = 超支
                for t in (5, 10, 15, 20):                # 在第 t 天做預測
                    so_far = test.total.to_numpy()[:t]
                    base = dict(source=src, month=months[i], mult=mult, day=t, y=y, actual=test.total.sum())
                    preds = {"base_rate": (totals[months[:i]] > budget).mean(),
                             "linear_01": float(so_far.mean() * len(test) > budget),
                             "linear_prob": linear_probability(train, so_far, len(test), budget)}
                    for k, p in preds.items():
                        rows.append({**base, "model": k, "p": p})
                    for m in METHODS:
                        for w in WINDOWS:
                            r = forecast(train, budget, test.date.iloc[0], so_far, m, w, n,
                                         np.random.default_rng([SEED, ord(src), i, t, int(mult * 10)]))
                            lo, hi = np.quantile(r["totals"], [0.05, 0.95])   # 90% 預測區間
                            rows.append({**base, "model": f"mc_{m}_{w or 'all'}", "p": r["p"],
                                         "covered": float(lo <= base["actual"] <= hi)})
    res = pd.DataFrame(rows)
    res["brier"] = (res.p - res.y) ** 2                  # Brier score：機率預測的均方誤差，越低越準
    return pd.concat([res, auto_select(res)], ignore_index=True)


def auto_select(res):
    """每個月份選「更早測試月份」Brier 最低的方法；不足 3 個月時用 mc_iid_all。"""
    out = []
    mc = res[res.model.str.startswith("mc_")]
    for (src, month), now in mc.groupby(["source", "month"]):
        past = mc[(mc.source == src) & (mc.month < month)]
        best = "mc_iid_all" if past.month.nunique() < 3 else past.groupby("model").brier.mean().idxmin()
        out.append(now[now.model == best].assign(model="mc_auto"))
    return pd.concat(out)


def block_ci(res, a, b, block=3, reps=4000):
    """Brier(a) − Brier(b) 的 95% 信賴區間；以「連續 3 個月」為區塊重抽（月與月可能相關，單月重抽會太樂觀）。"""
    key = ["source", "month"]
    diff = res[res.model == a].groupby(key).brier.mean() - res[res.model == b].groupby(key).brier.mean()
    series = [g.to_numpy() for _, g in diff.groupby(level=0)]
    rng = np.random.default_rng(SEED)
    means = []
    for _ in range(reps):
        parts = []
        for x in series:
            k = min(block, len(x))
            starts = rng.integers(0, len(x) - k + 1, int(np.ceil(len(x) / k)))
            parts.append(np.concatenate([x[s:s + k] for s in starts])[:len(x)])
        means.append(np.concatenate(parts).mean())
    return diff.mean(), *np.quantile(means, [0.025, 0.975])
