"""check_data.py — 預算模擬專題的資料合併與品質檢查。

在跑模擬或回測「之前」執行。任何 FAIL 都代表資料有問題，必須停止分析、先修正資料。
WARN 不會擋住分析，但必須由人看過並寫下處理方式。

用法（在專案根目錄）：
  python .claude/skills/budget-data-check/scripts/check_data.py
  python .claude/skills/budget-data-check/scripts/check_data.py --map 其他對照表.csv --daily 其他每日表.csv
  python .claude/skills/budget-data-check/scripts/check_data.py --report docs/skill_runs/run.md

結束代碼：0 = 全部通過（可能有 WARN）；1 = 有 FAIL，停止分析；2 = 找不到必要檔案。
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

VARIABLE = {"essential", "nonessential"}
VALID_GROUPS = VARIABLE | {"fixed", "transfer", "income"}


class Report:
    def __init__(self):
        self.rows: list[tuple[str, str, str, str]] = []  # (編號, 檢查, 結果, 說明)

    def add(self, cid: str, name: str, status: str, detail: str = ""):
        self.rows.append((cid, name, status, detail))

    @property
    def n_fail(self):
        return sum(r[2] == "FAIL" for r in self.rows)

    @property
    def n_warn(self):
        return sum(r[2] == "WARN" for r in self.rows)

    def markdown(self, meta: dict) -> str:
        verdict = ("**停止分析**：有 FAIL，請先修正資料再重跑本檢查。" if self.n_fail
                   else "可以進行分析" + ("；WARN 項目須由人確認並記錄處理方式。" if self.n_warn else "。"))
        lines = ["# 資料合併檢查報告", ""]
        lines += [f"- {k}：{v}" for k, v in meta.items()]
        lines += ["", f"結論：{verdict}（FAIL {self.n_fail}、WARN {self.n_warn}）", "",
                  "| 編號 | 檢查 | 結果 | 說明 |", "|---|---|---|---|"]
        for cid, name, status, detail in self.rows:
            lines.append(f"| {cid} | {name} | {status} | {detail.replace('|', '/')} |")
        lines += ["", "本報告只檢查資料的結構與一致性，不判斷統計方法或結論是否正確。"]
        return "\n".join(lines)


def load_cleaner(root: Path):
    """匯入專案的 python/01_clean.py，重用它讀原始檔的函數（檔名以數字開頭，需用 importlib）。"""
    spec = importlib.util.spec_from_file_location("clean", root / "python" / "01_clean.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_map(cmap: pd.DataFrame, raw: pd.DataFrame, rep: Report):
    need = {"source", "category_raw", "group"}
    if not need.issubset(cmap.columns):
        rep.add("C01", "對照表欄位", "FAIL", f"缺少欄位 {sorted(need - set(cmap.columns))}")
        return
    rep.add("C01", "對照表欄位", "PASS")

    dup = cmap[cmap.duplicated(["source", "category_raw"], keep=False)]
    if len(dup):
        keys = ", ".join(sorted({f"{s}/{c}" for s, c in dup[["source", "category_raw"]].itertuples(index=False)}))
        rep.add("C02", "對照表沒有重複鍵", "FAIL", f"重複的鍵：{keys}")
    else:
        rep.add("C02", "對照表沒有重複鍵", "PASS", f"{len(cmap)} 列")

    bad = cmap[~cmap["group"].isin(VALID_GROUPS)]
    rep.add("C03", "group 值合法", "FAIL" if len(bad) else "PASS",
            f"不合法：{bad['group'].unique().tolist()}" if len(bad) else "")

    merged = raw.merge(cmap[["source", "category_raw", "group"]], on=["source", "category_raw"], how="left")
    if len(merged) != len(raw):
        rep.add("C04", "合併後列數不變", "FAIL",
                f"合併前 {len(raw)} 列、合併後 {len(merged)} 列，膨脹 {len(merged) - len(raw)} 列（一對多合併）")
    else:
        rep.add("C04", "合併後列數不變", "PASS", f"{len(raw)} 列")

    unmapped = merged[merged["group"].isna()]
    if len(unmapped):
        cats = unmapped.groupby(["source", "category_raw"]).size()
        detail = ", ".join(f"{s}/{c}（{n} 筆）" for (s, c), n in cats.items())
        rep.add("C05", "每個類別都有對照", "FAIL", f"未對照：{detail}")
    else:
        rep.add("C05", "每個類別都有對照", "PASS")

    unused = cmap.merge(raw[["source", "category_raw"]].drop_duplicates(), how="left", indicator=True)
    unused = unused[unused["_merge"] == "left_only"]
    rep.add("C06", "對照表沒有多餘的類別", "WARN" if len(unused) else "PASS",
            ("原始資料中沒有：" + ", ".join(f"{s}/{c}" for s, c in unused[["source", "category_raw"]].itertuples(index=False)))
            if len(unused) else "")


def check_raw(raw: pd.DataFrame, rep: Report):
    na = raw["amount"].isna().sum()
    neg = (raw["amount"] < 0).sum()
    zero = (raw["amount"] == 0).sum()
    rep.add("R01", "金額沒有缺值或負值", "FAIL" if na or neg else "PASS",
            f"缺值 {na}、負值 {neg}" if na or neg else "")
    rep.add("R02", "0 元交易", "WARN" if zero else "PASS",
            f"{zero} 筆（清理時會排除，請確認不是漏填金額）" if zero else "")
    dups = raw.duplicated(["source", "date", "category_raw", "amount"]).sum()
    rep.add("R03", "同日同類同額的交易", "WARN" if dups else "PASS",
            f"{dups} 筆可能重複輸入，也可能是真的買了兩次（如兩趟公車），請抽查" if dups else "")


def check_daily(daily: pd.DataFrame, tx: pd.DataFrame | None, rep: Report):
    need = {"source", "date", "essential", "nonessential", "total", "month", "days_in_month"}
    if not need.issubset(daily.columns):
        rep.add("D01", "每日表欄位", "FAIL", f"缺少欄位 {sorted(need - set(daily.columns))}")
        return
    rep.add("D01", "每日表欄位", "PASS")
    daily = daily.copy()
    daily["date"] = pd.to_datetime(daily["date"])

    dup = daily.duplicated(["source", "date"]).sum()
    rep.add("D02", "每天只出現一次", "FAIL" if dup else "PASS", f"{dup} 個重複日期" if dup else "")

    gaps = []
    for src, d in daily.groupby("source"):
        span = pd.date_range(d["date"].min(), d["date"].max())
        missing = span.difference(d["date"])
        if len(missing):
            gaps.append(f"{src} 缺 {len(missing)} 天（如 {missing[0].date()}）")
    rep.add("D03", "日期連續不缺漏", "FAIL" if gaps else "PASS", "；".join(gaps))

    neg = (daily[["essential", "nonessential", "total"]] < 0).any(axis=1).sum()
    rep.add("D04", "沒有負的日支出", "FAIL" if neg else "PASS", f"{neg} 天" if neg else "")

    off = (daily["total"] - daily["essential"] - daily["nonessential"]).abs() > 1e-6
    rep.add("D05", "total = 必要 + 非必要", "FAIL" if off.any() else "PASS", f"{off.sum()} 天不符" if off.any() else "")

    per_month = daily.groupby(["source", "month"]).agg(n=("date", "size"), dim=("days_in_month", "first"))
    partial = per_month[per_month["n"] != per_month["dim"]]
    rep.add("D06", "只含完整月份", "FAIL" if len(partial) else "PASS",
            ", ".join(f"{s} {m}（{r.n}/{r.dim} 天）" for (s, m), r in partial.iterrows()) if len(partial) else "")

    if tx is not None:
        var = tx[tx["group"].isin(VARIABLE)].groupby("source")["amount"].sum()
        tot = daily.groupby("source")["total"].sum()
        diff = (tot - var.reindex(tot.index).fillna(0)).abs()
        bad = diff[diff > 0.01]
        rep.add("D07", "每日表加總 = 交易明細加總", "FAIL" if len(bad) else "PASS",
                ", ".join(f"{s} 差 {v:,.2f}" for s, v in bad.items()) if len(bad) else "")

        for src, g in tx[tx["group"].isin(VARIABLE)].groupby("source"):
            med = daily[daily["source"] == src].groupby("month")["total"].sum().median()
            big = g[g["amount"] > 0.3 * med].sort_values("amount", ascending=False)
            if len(big):
                top = ", ".join(f"{r.date[:10]} {r.detail} {r.amount:,.0f}" for r in big.head(3).itertuples())
                rep.add("O01", f"{src} 單筆超過月中位數 30%", "WARN",
                        f"{len(big)} 筆，最大：{top}。請確認是真實消費而非輸入錯誤，並決定是否保留")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="專案根目錄")
    ap.add_argument("--map", help="類別對照表（預設 data/category_map.csv）")
    ap.add_argument("--daily", help="每日表（預設 data/processed/daily.csv）")
    ap.add_argument("--transactions", help="交易明細（預設 data/processed/transactions.csv）")
    ap.add_argument("--report", help="另存 Markdown 報告的路徑")
    a = ap.parse_args(argv)

    root = Path(a.root).resolve()
    paths = {"map": Path(a.map) if a.map else root / "data" / "category_map.csv",
             "daily": Path(a.daily) if a.daily else root / "data" / "processed" / "daily.csv",
             "transactions": Path(a.transactions) if a.transactions else root / "data" / "processed" / "transactions.csv"}
    missing = [f"{k}: {p}" for k, p in paths.items() if not p.exists()]
    if missing:
        print("找不到必要檔案，請先執行 python python/01_clean.py：\n  " + "\n  ".join(missing))
        return 2

    rep = Report()
    raw = load_cleaner(root)
    raw_all = pd.concat([raw.load_A(), raw.load_B(), raw.load_C(), raw.load_D()], ignore_index=True)
    check_map(pd.read_csv(paths["map"]), raw_all, rep)
    check_raw(raw_all, rep)
    check_daily(pd.read_csv(paths["daily"]), pd.read_csv(paths["transactions"]), rep)

    meta = {"執行時間": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "對照表": paths["map"].name, "每日表": paths["daily"].name, "交易明細": paths["transactions"].name}
    md = rep.markdown(meta)
    print(md)
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(md, encoding="utf-8")
    return 1 if rep.n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
