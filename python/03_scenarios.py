"""03_scenarios.py — 用同一個模擬器回答提案中的四個子問題。

S1 不同預算水準下，月底前花完的機率與日期；非必要支出少 10% 能延後多久（問題一）
S2 相同平均支出、不同消費模式（固定 / 隨機 / 隨機＋偶發大額）的超支機率（問題二、四）
S3 每天非必要支出設上限，對超支機率的影響（問題三）
S4 哪一類支出最影響每月結餘：每月總支出變異數的類別分解（問題三後半）
"""
from pathlib import Path

import numpy as np
import pandas as pd

from budget_sim import simulate_month

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
SEED = 20251203
N_SIMS = 20000
D = 30


def survival_day(dep: np.ndarray, days: int) -> np.ndarray:
    """沒有用完預算的模擬記為 days + 1（撐過月底）。"""
    return np.where(np.isnan(dep), days + 1, dep)


def s1_budget_and_cut(daily: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for src, d in daily.groupby("source"):
        pool = d[["essential", "nonessential"]].to_numpy()
        med = d.groupby("month")["total"].sum().median()
        for mult in [0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.5]:
            res = {}
            for cut in [0.0, 0.1]:
                rng = np.random.default_rng([SEED, ord(src), int(mult * 100)])  # 同一組亂數：配對比較
                r = simulate_month(pool, med * mult, D, n_sims=N_SIMS, nonessential_cut=cut, rng=rng)
                res[cut] = r
            s0, s1 = survival_day(res[0.0].depletion_day, D), survival_day(res[0.1].depletion_day, D)
            gone = ~np.isnan(res[0.0].depletion_day)
            rows.append({"source": src, "budget_multiplier": mult,
                         "p_exceed": res[0.0].p_exceed, "p_exceed_cut10": res[0.1].p_exceed,
                         "median_depletion_day": float(np.median(res[0.0].depletion_day[gone])) if gone.any() else np.nan,
                         "mean_delay_days_if_depleted": float(np.mean(s1[gone] - s0[gone])) if gone.any() else np.nan,
                         "nonessential_share": d["nonessential"].sum() / d["total"].sum()})
    return pd.DataFrame(rows)


def synthetic_pool(pattern: str, n: int, rng, cv: float = 1.0, lump_p: float = 0.05,
                   lump_share: float = 0.4) -> np.ndarray:
    """產生平均每天 1/30（每月平均 = 1）的合成日支出。三種模式平均數相同。"""
    mu = 1.0 / D
    if pattern == "fixed":
        x = np.full(n, mu)
    elif pattern == "random":
        k = 1 / cv**2
        x = rng.gamma(k, mu / k, n)
    elif pattern == "random_lumps":
        k = 1 / cv**2
        base = rng.gamma(k, mu * (1 - lump_share) / k, n)
        x = base + (rng.random(n) < lump_p) * (mu * lump_share / lump_p)
    else:
        raise ValueError(pattern)
    return np.column_stack([np.zeros(n), x])


def s2_patterns() -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, sweep = [], []
    for pattern in ["fixed", "random", "random_lumps"]:
        pool = synthetic_pool(pattern, 200_000, np.random.default_rng([SEED, 1]))
        for mult in [1.0, 1.05, 1.1, 1.2, 1.3, 1.5]:
            r = simulate_month(pool, mult, D, n_sims=N_SIMS, rng=np.random.default_rng([SEED, 2]))
            rows.append({"pattern": pattern, "budget_multiplier": mult, "p_exceed": r.p_exceed,
                         "sd_monthly_total": r.totals.std()})
    for lump_p in [0.01, 0.02, 0.05, 0.1, 0.2]:
        for cv in [0.5, 1.0, 1.5]:
            pool = synthetic_pool("random_lumps", 200_000, np.random.default_rng([SEED, 3]),
                                  cv=cv, lump_p=lump_p)
            r = simulate_month(pool, 1.1, D, n_sims=N_SIMS, rng=np.random.default_rng([SEED, 4]))
            sweep.append({"lump_prob_per_day": lump_p, "daily_cv": cv, "budget_multiplier": 1.1,
                          "p_exceed": r.p_exceed, "sd_monthly_total": r.totals.std()})
    return pd.DataFrame(rows), pd.DataFrame(sweep)


def s3_daily_cap(daily: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for src, d in daily.groupby("source"):
        pool = d[["essential", "nonessential"]].to_numpy()
        budget = d.groupby("month")["total"].sum().median()
        for c in [0.25, 0.5, 1.0, 2.0, None]:
            cap = None if c is None else c * budget / D
            r = simulate_month(pool, budget, D, n_sims=N_SIMS, daily_cap=cap,
                               rng=np.random.default_rng([SEED, ord(src), 7]))
            rows.append({"source": src, "cap_as_share_of_daily_budget": c if c else np.inf,
                         "p_exceed": r.p_exceed, "median_total_over_budget": np.median(r.totals) / budget})
    return pd.DataFrame(rows)


def s4_variance_decomposition() -> pd.DataFrame:
    """每月總支出的變異數 = Σ_k Cov(類別 k 月支出, 總支出)，各類別貢獻比例加總為 1。"""
    tx = pd.read_csv(ROOT / "data" / "processed" / "transactions.csv")
    tx = tx[tx["group"].isin(["essential", "nonessential"])]
    rows = []
    for src, g in tx.groupby("source"):
        key = "detail" if src == "C" else "category_raw"  # C 的細項在 detail 欄
        m = g.pivot_table(index="month", columns=key, values="amount", aggfunc="sum", fill_value=0)
        total = m.sum(axis=1)
        var = total.var()
        for cat in m.columns:
            rows.append({"source": src, "category": cat, "group": g.loc[g[key] == cat, "group"].iloc[0],
                         "share_of_spending": m[cat].sum() / total.sum(),
                         "share_of_variance": m[cat].cov(total) / var})
    return pd.DataFrame(rows).sort_values(["source", "share_of_variance"], ascending=[True, False])


if __name__ == "__main__":
    daily = pd.read_csv(ROOT / "data" / "processed" / "daily.csv", parse_dates=["date"])
    pd.set_option("display.width", 200)
    s1 = s1_budget_and_cut(daily); s1.to_csv(OUT / "s1_budget_and_cut.csv", index=False)
    print("S1\n", s1.round(3).to_string(index=False))
    s2, s2b = s2_patterns()
    s2.to_csv(OUT / "s2_patterns.csv", index=False); s2b.to_csv(OUT / "s2_lump_sweep.csv", index=False)
    print("S2\n", s2.round(3).to_string(index=False)); print(s2b.round(3).to_string(index=False))
    s3 = s3_daily_cap(daily); s3.to_csv(OUT / "s3_daily_cap.csv", index=False)
    print("S3\n", s3.round(3).to_string(index=False))
    s4 = s4_variance_decomposition(); s4.to_csv(OUT / "s4_variance_by_category.csv", index=False)
    print("S4\n", s4.groupby("source").head(4).round(3).to_string(index=False))
