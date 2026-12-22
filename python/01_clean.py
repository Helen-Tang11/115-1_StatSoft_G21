"""01_clean.py — 讀取四份原始消費資料，統一欄位、對照類別、產生每日支出表。

執行：python python/01_clean.py        （在專案根目錄）
輸出：
  data/processed/transactions.csv   每筆交易（統一欄位）
  data/processed/daily.csv          每個來源、每一天的變動支出（必要 / 非必要）
  data/processed/monthly.csv        每月合計
  output/data_quality.csv           每份資料清理前後的列數與排除原因
"""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
VARIABLE_GROUPS = ["essential", "nonessential"]


def load_A() -> pd.DataFrame:
    df = pd.read_csv(RAW / "A_expenses_2022_2025.csv")
    # 時間為 UTC，原始資料沒有時區資訊可轉回當地時間，以 UTC 日期為準（限制已記錄於 README）
    dt = pd.to_datetime(df["date"], utc=True)
    return pd.DataFrame({"source": "A", "date": dt.dt.tz_localize(None).dt.normalize(),
                         "category_raw": df["category"], "detail": df["category"],
                         "amount": df["amount"], "currency": "unknown"})


def load_B() -> pd.DataFrame:
    df = pd.read_csv(RAW / "B_expenses_BYN_2025.csv")
    return pd.DataFrame({"source": "B", "date": pd.to_datetime(df["date_time"]).dt.normalize(),
                         "category_raw": df["category"], "detail": df["category"],
                         "amount": df["amount"], "currency": df["currency"]})


def load_C() -> pd.DataFrame:
    df = pd.read_excel(RAW / "C_expenses_PHP_2020_2022.xlsx")
    return pd.DataFrame({"source": "C", "date": pd.to_datetime(df["Date"]).dt.normalize(),
                         "category_raw": df["Category"], "detail": df["Expenses"],
                         "amount": df["Amount"], "currency": "PHP"})


def load_D() -> pd.DataFrame:
    df = pd.read_excel(RAW / "D_income_expense_2021.xlsx")
    # Amount：支出為負、收入為正；統一改為正數金額，收入另以類別 income 標示
    return pd.DataFrame({"source": "D", "date": pd.to_datetime(df["Date"]).dt.normalize(),
                         "category_raw": df["Sub-category"], "detail": df["Description"],
                         "amount": df["Amount"].abs(), "currency": "unknown"})


def full_months(dates: pd.Series) -> pd.PeriodIndex:
    """只保留資料完整涵蓋的月份：第一個月若從 8 號以後才開始記帳、
    最後一個月若在月底前 3 天以上就停止，視為不完整月份並排除。"""
    first, last = dates.min(), dates.max()
    months = pd.period_range(first.to_period("M"), last.to_period("M"), freq="M")
    if first.day > 7:
        months = months[1:]
    if (last.to_period("M").days_in_month - last.day) > 3:
        months = months[:-1]
    return months


def main() -> int:
    cmap = pd.read_csv(ROOT / "data" / "category_map.csv")
    raw = pd.concat([load_A(), load_B(), load_C(), load_D()], ignore_index=True)
    quality = []

    tx = raw.merge(cmap[["source", "category_raw", "group"]], on=["source", "category_raw"],
                   how="left", validate="many_to_one")
    if len(tx) != len(raw):  # 合併後列數膨脹 = 對照表有重複鍵
        raise RuntimeError(f"合併後列數由 {len(raw)} 變成 {len(tx)}，對照表有重複鍵")
    unmapped = tx[tx["group"].isna()][["source", "category_raw"]].drop_duplicates()
    if len(unmapped):
        raise RuntimeError(f"以下類別沒有對照，請補到 category_map.csv：\n{unmapped}")

    for src, g in tx.groupby("source"):
        months = full_months(g["date"])
        in_months = g["date"].dt.to_period("M").isin(months)
        row = {"source": src, "rows_raw": len(g),
               "zero_amount": int((g["amount"] == 0).sum()),
               "missing_amount": int(g["amount"].isna().sum()),
               "outside_full_months": int((~in_months).sum()),
               "transfer_rows": int((g["group"] == "transfer").sum()),
               "income_rows": int((g["group"] == "income").sum()),
               "fixed_rows": int((g["group"] == "fixed").sum()),
               "first_full_month": str(months[0]), "last_full_month": str(months[-1]),
               "n_full_months": len(months)}
        keep = in_months & g["amount"].notna() & (g["amount"] > 0)
        row["rows_kept_all_groups"] = int(keep.sum())
        row["rows_kept_variable"] = int((keep & g["group"].isin(VARIABLE_GROUPS)).sum())
        quality.append(row)
        tx.loc[g.index, "keep"] = keep

    tx = tx[tx["keep"].astype(bool)].drop(columns="keep")
    tx["month"] = tx["date"].dt.to_period("M").astype(str)
    OUT.mkdir(parents=True, exist_ok=True)
    tx.sort_values(["source", "date"]).to_csv(OUT / "transactions.csv", index=False)

    # 每日表：補齊沒有消費的日子（記為 0），假設使用者每筆都有記帳
    var = tx[tx["group"].isin(VARIABLE_GROUPS)]
    daily_parts = []
    for q in quality:
        src = q["source"]
        days = pd.date_range(pd.Period(q["first_full_month"]).start_time,
                             pd.Period(q["last_full_month"]).end_time.normalize(), freq="D")
        piv = (var[var["source"] == src]
               .pivot_table(index="date", columns="group", values="amount", aggfunc="sum")
               .reindex(days, fill_value=0.0)
               .reindex(columns=VARIABLE_GROUPS, fill_value=0.0)
               .fillna(0.0))
        piv.index.name = "date"
        piv = piv.reset_index()
        piv.insert(0, "source", src)
        daily_parts.append(piv)
    daily = pd.concat(daily_parts, ignore_index=True)
    daily["total"] = daily["essential"] + daily["nonessential"]
    daily["month"] = daily["date"].dt.to_period("M").astype(str)
    daily["day"] = daily["date"].dt.day
    daily["days_in_month"] = daily["date"].dt.days_in_month
    # 標準化：除以該來源每月變動支出的中位數，讓不同幣別可以放在一起比較。
    # 只用在跨來源的圖表與情境分析；回測時預算由「過去月份」重新計算，不受此影響。
    monthly = (daily.groupby(["source", "month"])[["essential", "nonessential", "total"]]
               .sum().reset_index())
    scale = monthly.groupby("source")["total"].median().rename("scale")
    daily = daily.merge(scale, on="source")
    daily["total_norm"] = daily["total"] / daily["scale"]
    daily.to_csv(OUT / "daily.csv", index=False)
    fixed_income = (tx[tx["group"].isin(["fixed", "income"])]
                    .groupby(["source", "month", "group"])["amount"].sum()
                    .unstack(fill_value=0.0).reset_index())
    monthly = monthly.merge(fixed_income, on=["source", "month"], how="left").fillna(0.0)
    monthly.to_csv(OUT / "monthly.csv", index=False)

    (ROOT / "output").mkdir(exist_ok=True)
    qdf = pd.DataFrame(quality).merge(scale, on="source")
    qdf.to_csv(ROOT / "output" / "data_quality.csv", index=False)
    print(qdf.to_string(index=False))
    print(f"\n每日表 {len(daily)} 列；每月表 {len(monthly)} 列")
    return 0


if __name__ == "__main__":
    sys.exit(main())
