"""04_figures.py — 由 output/ 內的結果表產生報告與簡報用的圖（PNG, 16:9 友善尺寸）。"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# 中文字型：依序找 Noto Sans CJK TC / Microsoft JhengHei / PingFang TC，找不到就用預設字型
for name in ["Noto Sans CJK TC", "Microsoft JhengHei", "PingFang TC", "Heiti TC"]:
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                     "xtick.color": "#666666", "ytick.color": "#666666",
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8,
                     "font.size": 13, "axes.titlesize": 15, "legend.frameon": False})
C = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # 固定順序的類別色
SRC_NAME = {"A": "A（2022–25，4.6 千筆）", "B": "B（白俄 BYN，2025）",
            "C": "C（菲律賓 PHP，2020–22）", "D": "D（含收入，2021）"}


def fig_backtest():
    s = pd.read_csv(OUT / "backtest_summary.csv")
    s = s[(s["source"] == "ALL") & (s["multiplier"] == 1.0)]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for col, label, c, m in [("brier_linear", "線性外推（基準）", C[1], "s"),
                             ("brier_base_rate", "過去超支比例（基準）", C[3], "^"),
                             ("brier_mc", "蒙地卡羅模擬", C[0], "o")]:
        ax.plot(s["checkpoint_day"], s[col], color=c, lw=2, marker=m, ms=8, label=label)
        last = s.iloc[-1]
        ax.annotate(label, (last["checkpoint_day"], last[col]), xytext=(8, 0),
                    textcoords="offset points", va="center", color="#191919", fontsize=12)
    ax.set_xticks([5, 10, 15, 20]); ax.set_xlim(4, 26); ax.set_ylim(0, 0.45)
    ax.set_xlabel("在本月第幾天做預測"); ax.set_ylabel("Brier score（越低越準）")
    ax.set_title("預測「本月會不會超支」：模擬法在每個時間點都比線性外推準\n"
                 "4 份資料合併，68 個測試月份，預算 = 過去月份中位數", loc="left")
    ax.legend(loc="lower left")
    fig.tight_layout(); fig.savefig(FIG / "fig1_backtest_brier.png", dpi=200); plt.close(fig)


def fig_budget_cut():
    s = pd.read_csv(OUT / "s1_budget_and_cut.csv")
    fig, axes = plt.subplots(1, 4, figsize=(14, 4.8), sharey=True)
    for ax, (src, g) in zip(axes, s.groupby("source")):
        ax.plot(g["budget_multiplier"], g["p_exceed"], color=C[0], lw=2, marker="o", ms=7, label="目前習慣")
        ax.plot(g["budget_multiplier"], g["p_exceed_cut10"], color=C[1], lw=2, marker="s", ms=7,
                ls="--", label="非必要支出 −10%")
        ax.set_title(SRC_NAME[src], fontsize=13, loc="left")
        ax.set_xlabel("預算 ÷ 歷史每月中位數")
    axes[0].set_ylabel("月底前花完預算的機率"); axes[0].set_ylim(0, 1)
    axes[0].legend(loc="upper right", fontsize=11)
    fig.suptitle("提高預算或少花 10% 非必要支出，都會降低花完預算的機率；降低幅度因人而異", x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "fig2_budget_and_cut.png", dpi=200); plt.close(fig)


def fig_patterns():
    s = pd.read_csv(OUT / "s2_patterns.csv")
    names = {"fixed": "固定消費（每天一樣）", "random": "隨機消費",
             "random_lumps": "隨機＋偶發大額"}
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for (p, g), c, m in zip(s.groupby("pattern", sort=False), [C[2], C[0], C[1]], ["^", "o", "s"]):
        ax.plot(g["budget_multiplier"], g["p_exceed"], color=c, lw=2, marker=m, ms=8, label=names[p])
    ax.set_xlabel("每月預算 ÷ 平均每月支出"); ax.set_ylabel("超支機率"); ax.set_ylim(-0.02, 0.55)
    ax.set_title("三種消費模式平均支出相同：有偶發大額時，多給預算的效果明顯變差\n"
                 "合成資料，每種模式 20,000 次模擬", loc="left")
    ax.legend()
    fig.tight_layout(); fig.savefig(FIG / "fig3_spending_patterns.png", dpi=200); plt.close(fig)


def fig_variance():
    s = pd.read_csv(OUT / "s4_variance_by_category.csv")
    fig, axes = plt.subplots(1, 4, figsize=(15, 5))
    for ax, (src, g) in zip(axes, s.groupby("source")):
        g = g.head(5).iloc[::-1]
        y = range(len(g))
        ax.barh([i + 0.2 for i in y], g["share_of_spending"], height=0.38, color=C[2], label="佔總支出")
        ax.barh([i - 0.2 for i in y], g["share_of_variance"], height=0.38, color=C[0], label="佔每月波動")
        ax.set_yticks(list(y)); ax.set_yticklabels(g["category"], fontsize=11)
        ax.set_title(SRC_NAME[src], fontsize=13, loc="left"); ax.set_xlim(0, 0.85)
        ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper right", ncol=2, fontsize=12)
    fig.suptitle("影響每月結餘最大的，往往不是花最多的類別，而是金額忽大忽小的類別", x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "fig4_variance_by_category.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    fig_backtest(); fig_budget_cut(); fig_patterns(); fig_variance()
    print("圖已輸出至", FIG)
