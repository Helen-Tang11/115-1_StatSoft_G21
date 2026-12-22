"""11_backtest_by_source.py — 分來源呈現滾動起點回測（expanding-window rolling-origin backtest）。

回測設計與 06 相同（improved_backtest.run，同一亂數種子，結果一致）：
每份資料從第 MIN_TRAIN+1 個月開始，每次只用「測試月之前的所有月份」訓練、預測下一個月。
本腳本不改變設計，只把每份資料的訓練月數、測試期間、測試月數、預測次數、Brier 與 90% 涵蓋率分開列出，
並以「測試月」為單位計算 Brier 差的區塊 bootstrap 信賴區間。

注意：同一個測試月的 4 個預測日 × 2 種預算倍數不是獨立樣本；有效樣本數是「測試月數」。

輸出：output/improved/backtest_by_source.csv
執行：python python/11_backtest_by_source.py
"""
from pathlib import Path

import pandas as pd

import improved_backtest as backtest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "improved"
MODEL, BASE, LIN = "mc_month_all", "base_rate", "linear_prob"


def summarize(res: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame:
    rows = []
    groups = [(s, res[res.source == s], daily[daily.source == s]) for s in sorted(res.source.unique())]
    groups.append(("全部", res, daily))
    for name, r, d in groups:
        r1 = r[r.mult == 1.0]                                    # 預算 = 訓練月份中位數
        b = r1.groupby("model").brier.mean()
        diff, lo, hi = backtest.block_ci(r1, MODEL, BASE)
        months = d.groupby("source").month.nunique()
        test = sorted(r.month.unique())
        rows.append({
            "source": name,
            "months_total": int(months.sum()),
            "train_months": f"{backtest.MIN_TRAIN}–{int(months.max()) - 1}" if name != "全部" else "依來源",
            "test_period": f"{test[0]}～{test[-1]}",
            "test_months": int(r1.groupby(["source", "month"]).ngroups),
            "forecasts": int(len(r1[r1.model == MODEL])),
            "brier_model": b[MODEL], "brier_base_rate": b[BASE], "brier_linear_prob": b[LIN],
            "diff_model_minus_base": diff, "ci_lo": lo, "ci_hi": hi,
            "coverage90": r1[r1.model == MODEL].covered.mean(),
            "model_beats_base": bool(hi < 0),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    daily = pd.read_csv(ROOT / "data/processed/daily.csv", parse_dates=["date"])
    res = backtest.run(daily)
    out = summarize(res, daily)
    out.round(3).to_csv(OUT / "backtest_by_source.csv", index=False)
    print(out.round(3).to_string(index=False))
