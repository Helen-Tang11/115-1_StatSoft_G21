"""07_category_data.py — 依「消費類別」整理每日支出，並算出計算機用的「典型參考金額」（各來源平均月支出的中位數）。

類別只收「四份資料裡真的有、且能對應到的支出」（沒有的類別不列，例如房租屬固定支出，不在變動支出內）。
  data/consumption_category_map.csv     每個來源的原始類別 → 消費類別（可人工檢查）
  data/processed/daily_category.csv     每天各類別的支出（以各來源「每月變動支出中位數」為 1 標準化，單位無關）
  output/category_presets.csv           各類別的來源型示意參考值（新台幣／月）與主計總處一人戶參考值
典型參考金額 = 最多四個來源各自平均月支出的中位數；不是個人或家庭代表值，計算機只在使用者未輸入類別時當作預設支出型態。
（與計算機的換算一致：輸入的金額就是「平均每月」；稀有的大額支出會被平均進去，不會被當成每個月都花。）
換成新台幣的方法：標準化單位 1 ≈ 主計總處 114 年一人戶「扣除住宅與保險」後的每月消費
（資料本身就排除房租等固定支出，所以用同樣口徑）。這是換算上的假設；使用者可直接輸入自己的金額。
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
# 類別 -> (屬性, {來源: [原始類別]})。C 的原始類別太粗（生存／可選／意外），改用 detail 欄位對照。
CATS = {
    "餐飲外食": ("非必要", {"A": ["Restuarant", "Coffe", "Business lunch"], "B": ["Cafe", "Food"], "C": ["Food/Drinks", "Eating/Going Out"], "D": ["Restaurant", "Coffee"]}),
    "超市與日用品": ("必要", {"A": ["Market"], "C": ["Grocery", "Personal care items (drugstore)"], "D": ["Groceries"]}),
    "交通": ("必要", {"A": ["Transport", "Taxi", "Fuel", "Rent Car"], "B": ["Public transport", "Taxi"], "C": ["Transportation"], "D": ["Taxi", "Fueling"]}),
    "服飾與購物": ("非必要", {"A": ["Clothing", "Tech"], "B": ["Clothes", "Bought for myself"], "C": ["Clothing/Shoes/Personal Items"], "D": ["Clothes"]}),
    "居家用品": ("非必要", {"C": ["Home"], "D": ["Furnishings"]}),
    "娛樂休閒與旅遊": ("非必要", {"A": ["Events", "Film/enjoyment", "joy", "Sport", "Travel", "Motel"], "B": ["Leisure"], "C": ["Entertainment/Subscriptions", "Cable"], "D": ["Entertainment"]}),
    "醫療健康": ("必要", {"A": ["Health"], "B": ["Health"], "C": ["Healthcare", "Health Insurance"], "D": ["Doctor"]}),
    "學習與教育": ("必要", {"A": ["Learning"], "B": ["University"], "C": ["Magazines/Newspapers/Books"]}),
    "通訊": ("必要", {"A": ["Phone"], "C": ["Phone/Internet"]}),
    "禮物與捐款": ("非必要", {"B": ["Gifts"], "D": ["Gifts", "Donation"]}),
    "其他": ("必要", {"A": ["Other"], "B": ["Other", "Fines", "Job"], "C": ["Bank fees", "Others", "Hair Cut"]}),
}
# 主計總處第 1 表（一人戶）對應的項目編號；找不到對應的類別就不顯示參考值
TW = {"餐飲外食": "11.", "超市與日用品": "1.", "交通": "7.", "服飾與購物": "3.", "居家用品": "5.",
      "娛樂休閒與旅遊": "9.", "醫療健康": "6.", "學習與教育": "10.", "通訊": "8.", "其他": "13."}


def taiwan() -> tuple[dict, float]:
    t = pd.read_excel(ROOT / "data/benchmark/taiwan_table1.xlsx", header=None)
    start = next(i for i in t.index if str(t.at[i, 0]).startswith("四、消費支出"))
    rows = {str(r[0]).replace("\u3000", "").strip(): float(r[2]) for _, r in t.loc[start:].iterrows() if pd.notna(r[2])}
    by_no = lambda no: next(v for k, v in rows.items() if k.startswith(no))
    scale = (rows["四、消費支出"] - by_no("4.") - by_no("12.")) / 12      # 扣除住宅與保險的每月消費（元）
    return {c: by_no(no) / 12 for c, no in TW.items()}, scale


def main():
    key = [(s, k, c) for c, (_, m) in CATS.items() for s, ks in m.items() for k in ks]
    cmap = pd.DataFrame(key, columns=["source", "key", "category"])
    cmap.to_csv(ROOT / "data/consumption_category_map.csv", index=False)
    tx = pd.read_csv(ROOT / "data/processed/transactions.csv", parse_dates=["date"])
    tx = tx[tx.group.isin(["essential", "nonessential"])].copy()        # 只取變動支出（與 daily.csv 同口徑）
    tx["key"] = np.where(tx.source == "C", tx.detail, tx.category_raw)
    tx = tx.merge(cmap, on=["source", "key"], how="left")
    assert tx.category.notna().all(), tx[tx.category.isna()][["source", "key"]].drop_duplicates()   # 不允許漏對照
    daily = pd.read_csv(ROOT / "data/processed/daily.csv", parse_dates=["date"])
    unit = daily.groupby(["source", "month"]).total.sum().groupby("source").median()   # 各來源每月中位數 = 1
    piv = tx.pivot_table(index=["source", "date"], columns="category", values="amount", aggfunc="sum", fill_value=0)
    dc = daily[["source", "date", "month"]].merge(piv.reset_index(), on=["source", "date"], how="left").fillna(0)
    names = list(CATS)
    dc[names] = dc[names].div(dc.source.map(unit), axis=0).round(5)
    dc.to_csv(ROOT / "data/processed/daily_category.csv", index=False)
    mon = dc.groupby(["source", "month"])[names].sum()
    tw, scale = taiwan()
    per = mon.groupby('source')[names].mean()                           # 每個來源、每類別的平均月支出（標準化）
    rows = []
    for c in names:
        pos = mon[c][mon[c] > 0]
        v = per.loc[list(CATS[c][1]), c].to_numpy() * scale          # 有這類支出的各人，平均每月花多少（新台幣）
        typical = float(np.round(np.median(v), -2))
        rows.append(dict(category=c, group=CATS[c][0], typical=typical, mu=mon[c].mean(),
                         source_count=int((per[c] > 0).sum()), months_with_spend=len(pos) / len(mon),
                         preset_basis="illustrative_source_level_median", taiwan_monthly=round(tw[c]) if c in tw else ""))
    pd.DataFrame(rows).round(4).to_csv(ROOT / "output/category_presets.csv", index=False, encoding="utf-8")
    print(f"換算單位 1 = NT${scale:,.0f}／月\n", pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
