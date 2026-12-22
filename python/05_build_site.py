"""05_build_site.py — 把各消費類別的每日支出嵌入網頁，產生 site/calculator.html（可離線開啟，不需要伺服器）。

資料來自 07_category_data.py（data/processed/daily_category.csv、output/category_presets.csv）。
網頁裡每個類別一列，可自己輸入金額；「典型參考金額」只在未輸入類別時當預設支出型態。
執行：python python/05_build_site.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCALE = 23158      # 07_category_data.py 印出的換算單位（元／月）；若資料改變請同步（測試會檢查）


def build_profiles() -> dict:
    dc = pd.read_csv(ROOT / "data/processed/daily_category.csv")
    pre = pd.read_csv(ROOT / "output/category_presets.csv")
    months = [g.index.tolist() for _, g in dc.groupby(["source", "month"], sort=True)]   # 每個月份的日列索引
    cats = [dict(n=r.category, g=int(r.group == "非必要"), typ=int(r.typical),
                 mu=float(r.mu), tw=int(r.taiwan_monthly) if pd.notna(r.taiwan_monthly) else 0) for r in pre.itertuples()]
    return {"S": SCALE, "cats": cats, "months": months, "y": [dc[c.get("n")].round(4).tolist() for c in cats]}


if __name__ == "__main__":
    html = (ROOT / "site/template.html").read_text(encoding="utf-8")
    loso = pd.read_csv(ROOT / "output/improved/category_mode_loso.csv", index_col=0)
    by = pd.read_csv(ROOT / "output/improved/category_mode_loso_by_source.csv", index_col=0)
    preset = pd.read_csv(ROOT / "output/improved/category_preset_validation.csv")
    preset10 = preset[preset.day == 10].set_index("profile")
    for k, v in {"__L10__": f"{loso.loc[10, 'brier_category_mode']:.3f}", "__B10__": f"{loso.loc[10, 'brier_base_rate']:.3f}",
                 "__LD__": f"{by.loc['D', 'brier_category_mode']:.3f}", "__BD__": f"{by.loc['D', 'brier_base_rate']:.3f}",
                 "__PTM10__": f"{preset10.loc['typical', 'brier_preset']:.3f}"}.items():
        html = html.replace(k, v)
    assert html.count("__PROFILES__") == 1
    html = html.replace("__PROFILES__", json.dumps(build_profiles(), ensure_ascii=False, separators=(",", ":")))
    (ROOT / "site/calculator.html").write_text(html, encoding="utf-8")
    print(f"site/calculator.html 已產生（{len(html) / 1024:.0f} KB）")
