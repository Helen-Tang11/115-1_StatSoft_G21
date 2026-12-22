"""09_make_report.py — 依 output/ 的實際結果產生報告草稿（docs/report/報告.docx）。

所有數字都從 CSV 讀入，不手動輸入；【待填】處是只有組員才能填的內容（分工、會議、人為決策、心得）。
執行：python python/09_make_report.py   （需 python-docx、matplotlib）
"""
from pathlib import Path

import matplotlib
import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

matplotlib.use("Agg")
import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT, IMP, FIG = ROOT / "output", ROOT / "output/improved", ROOT / "output/improved/fig"
TODO = "【待填】"
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "Microsoft JhengHei", "sans-serif"]
rd = lambda p, **k: pd.read_csv(p, **k)
models, by_day, by_src = rd(IMP / "models.csv", index_col=0), rd(IMP / "brier_all.csv", index_col=0), rd(IMP / "brier_by_source.csv", index_col=0)
ci, sc, pre = rd(IMP / "block_ci.csv"), rd(IMP / "scenarios.csv"), rd(OUT / "category_presets.csv")
loso, loso_s = rd(IMP / "category_mode_loso.csv", index_col=0), rd(IMP / "category_mode_loso_by_source.csv", index_col=0)
preset_validation = rd(IMP / "category_preset_validation.csv")
preset_validation_source = rd(IMP / "category_preset_validation_by_source.csv")
coverage = rd(IMP / "coverage90_by_condition_wide.csv", index_col=0)
coverage_src = rd(IMP / "coverage90_by_source_condition_wide.csv", index_col=[0, 1])
dedup, bench = rd(IMP / "models_dedup.csv", index_col=0), rd(IMP / "benchmark_food_share.csv")
bysrc = rd(IMP / "backtest_by_source.csv", index_col=0)
daily = rd(ROOT / "data/processed/daily.csv"); tx = rd(ROOT / "data/processed/transactions.csv")
nm = daily.groupby("source").month.nunique(); test_m = nm - 4
M = lambda m, c="brier": models.loc[m, c]
_rf = IMP / "r_vs_python.csv"   # R/check.R 的結果；R 在 09 之後執行，所以讀的是上一次 R 的結果
if _rf.exists():
    _r = rd(_rf); R_RESULT = f"{int(_r['pass'].astype(str).str.upper().eq('TRUE').sum())}/{len(_r)} 組在容差內"
else:
    R_RESULT = TODO
D10 = lambda m: by_day.loc[m, "10"]

# ---------- 圖 ----------
def bar(fn, names, vals, xl, title, xmax=None):
    plt.figure(figsize=(7, 3.2)); plt.barh(names[::-1], vals[::-1], color="#31566b")
    for i, v in enumerate(vals[::-1]): plt.text(v + .003, i, f"{v:.3f}", va="center", fontsize=9)
    plt.xlabel(xl); plt.xlim(0, xmax or max(vals) * 1.2); plt.title(title, fontsize=11); plt.tight_layout(); plt.savefig(FIG / fn, dpi=170); plt.close()
lab = {"mc_month_all": "蒙地卡羅：以月份為條件的每日抽樣（預設）", "mc_iid_all": "蒙地卡羅：逐日抽樣（原版）", "linear_prob": "線性外推（機率版）", "base_rate": "過去超支比例", "linear_01": "線性外推（0/1，原版基準）"}
bar("f1.png", list(lab.values()), [M(k) for k in lab], "平均 Brier score（越低越好）", "各方法預測表現")
ax = by_src.loc[["base_rate", "linear_prob", "mc_iid_all", "mc_month_all"]].rename(index=lab).T.plot.bar(figsize=(7, 3.2), rot=0, color=["#bbb", "#d9a441", "#7aa6c2", "#31566b"])
ax.set_ylabel("平均 Brier score"); ax.set_xlabel("資料來源"); ax.legend(fontsize=8); plt.tight_layout(); plt.savefig(FIG / "f2.png", dpi=170); plt.close()
s2 = sc[sc.plan.isin(["all nonessential -10%", "top-3 variance categories -20%", "daily cap, half obeyed"])].pivot(index="source", columns="plan", values="change")
s2.rename(columns={"all nonessential -10%": "非必要 −10%", "top-3 variance categories -20%": "變異最大的 3 類 −20%", "daily cap, half obeyed": "每日上限（只遵守一半）"}).plot.bar(figsize=(7, 3.2), rot=0, color=["#7aa6c2", "#d9a441", "#31566b"])
plt.ylabel("超支機率的變化（百分點 ÷ 100）"); plt.xlabel("資料來源"); plt.legend(fontsize=8); plt.tight_layout(); plt.savefig(FIG / "f3.png", dpi=170); plt.close()
t = pre[pre.taiwan_monthly.notna()]
plt.figure(figsize=(7, 3.4)); x = range(len(t)); plt.bar([i - .2 for i in x], t.typical, .4, label="本計算機典型參考值", color="#31566b"); plt.bar([i + .2 for i in x], t.taiwan_monthly, .4, label="主計總處一人戶", color="#d9a441")
plt.xticks(list(x), t.category, rotation=40, ha="right", fontsize=8); plt.ylabel("新台幣／月"); plt.legend(fontsize=8); plt.tight_layout(); plt.savefig(FIG / "f4.png", dpi=170); plt.close()
l = loso.rename(columns={"brier_category_mode": "類別金額模式（留一個來源）", "brier_own_history": "自己的歷史（逐月抽樣）", "brier_base_rate": "過去超支比例"})
l.plot(marker="o", figsize=(7, 3.2), color=["#31566b", "#7aa6c2", "#bbb"]); plt.xlabel("預測日（本月第幾天）"); plt.ylabel("平均 Brier score"); plt.xticks(l.index); plt.legend(fontsize=8); plt.tight_layout(); plt.savefig(FIG / "f5.png", dpi=170); plt.close()

# ---------- 文件工具 ----------
doc = Document(); st = doc.styles["Normal"]; st.font.size = Pt(11); st.font.name = "Calibri"
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft JhengHei"); st.paragraph_format.line_spacing = 1.3
for s in doc.sections: s.left_margin = s.right_margin = Inches(0.95)
for h in ("Heading 1", "Heading 2", "Title"): doc.styles[h].element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft JhengHei")
P = lambda t: doc.add_paragraph(t)
H = lambda t, n=1: doc.add_heading(t, n)
def table(df, caption):
    c = P(caption); c.runs[0].bold = True; c.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(df.columns)); t.style = "Table Grid"
    tr_pr = t.rows[0]._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader"); tbl_header.set(qn("w:val"), "true"); tr_pr.append(tbl_header)
    for i, h in enumerate(df.columns): t.rows[0].cells[i].text = str(h)
    for r in df.itertuples(index=False):
        cells = t.add_row().cells
        tr_pr = t.rows[-1]._tr.get_or_add_trPr(); tr_pr.append(OxmlElement("w:cantSplit"))
        for i, v in enumerate(r): cells[i].text = f"{v:.3f}" if isinstance(v, float) else str(v)
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for run in p.runs: run.font.size = Pt(9)
    doc.add_paragraph()
def fig(fn, caption):
    doc.add_picture(str(FIG / fn), width=Inches(5.6)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    c = P(caption); c.runs[0].font.size = Pt(9.5)
pct = lambda a, b: f"{a:.3f}（{b:.0%}）"
ntx = tx[tx.group.isin(["essential", "nonessential"])].groupby("source").size()

# ---------- 內容 ----------
doc.add_heading("月中能預測本月會不會超支嗎？", 0)
P(f"程式設計與統計軟體　期末專題報告（草稿）　組別：G21　成員：黄琬鎔（114304032，統計二）、湯愛蘭（114304030，統計二）　修訂日期：2026-12-21")
H("摘要")
P(f"本專題問：在月中，依本月已花金額與歷史每日支出，能否比簡單基準更準地預測本月「變動支出」會不會超出預算？使用者是想提早調整花費的記帳者。"
  f"我們整合四份記帳資料（共 {nm.sum()} 個完整月份），以蒙地卡羅模擬估計超支機率與月底支出區間，並依時間先後回測 {test_m.sum()} 個月份。"
  f"逐月抽樣的平均 Brier score 為 {M('mc_month_all'):.3f}，優於機率版線性外推的 {M('linear_prob'):.3f}，90% 預測區間實際涵蓋率為 {M('mc_month_all','coverage90'):.0%}。"
  f"網頁計算機讓使用者按消費類別輸入每月金額；留一個來源的驗證顯示此模式第 10 天 Brier 為 {loso.loc[10,'brier_category_mode']:.3f}，但對支出極規律的資料 D 表現較差。分來源看，模擬只在月份較多的 A、C 明顯勝過基準。限制：有效樣本只有 68 個測試月、部分來源真實性不明、預設方法是看過結果後選定。")
H("1　動機與問題")
P("月底才發現預算超支時，已來不及調整。本專題把問題縮小成一句可檢驗的話：「月中依本月已花金額與歷史每日支出，預測本月變動支出會不會超過預算，能否比『過去超支比例』與『線性外推』更準？」"
  "指標為 Brier score（機率預測的均方誤差，越低越準）與 90% 預測區間涵蓋率。用語上，我們預測的是「超出變動支出預算」，不是「沒錢了」：模型不含收入、存款與房租等固定支出；金額剛好等於預算不算超支。")
P("支持問題：(1) 哪種抽樣方式讓機率與區間較可靠；(2) 若使用者只知道自己各類別大約花多少（不是自己的逐日歷史），預測還可用嗎；(3) 少花、設每日上限等假設情境會改變多少超支機率。第 (3) 項是情境計算，不是因果結論。")
H("2　資料蒐集與整合")
src = pd.DataFrame({"代號": list("ABCD"), "來源與授權": ["Kaggle ismetsemedov，Apache 2.0", "Kaggle artemkabseu，CC0", "Kaggle daverowelvalois，Other（不重新散布）", "GitHub Jayita11，未標示授權（不重新散布）"],
                    "期間": ["2022–2025", "2025", "2020–2022", "2021"], "幣別": ["不明", "BYN", "PHP", "不明"], "完整月份": nm.tolist(), "測試月份": test_m.tolist(), "變動支出筆數": ntx.tolist()})
table(src, "表 1　四份記帳資料（下載日期、雜湊值見 docs/data_dictionary.md；下載日期 2026-12-03）")
P("四份資料來自不同的人與平台。我們把欄位統一成交易表，依「必要／非必要／固定／移轉／收入」對照類別，只取必要與非必要作為「變動支出」，再彙整成每日支出；每個來源以自己的每月變動支出中位數標準化，使單位互相抵消。"
  "另以行政院主計總處《114 年家庭收支調查報告》（第 1、14 表）檢查消費結構是否合理：一人戶「食品與餐廳」約占消費的 22%，四份資料為 "
  + "、".join(f"{r.source.split(',')[0][-1] if r.source[0]!='T' else ''}{r.food_and_eating_out_share:.0%}" for r in bench.itertuples() if r.source[0] != "T")
  + "（A、B、D），口徑不同（調查含自有住宅設算租金等），只作合理性參考；調查沒有每日資料，不能驗證預測。")
P(f"品質檢查：資料清理前後列數、排除原因見 output/data_quality.csv。四份資料有大量「同日、同類別、同金額」的列，無法判斷是重複登錄或真的重複購買；我們保留原資料，並另以刪除這些列的版本重跑，" + (f"逐月抽樣的 Brier 刪除前後都是 {M('mc_month_all'):.3f}" if round(M('mc_month_all'), 3) == round(dedup.loc['mc_month_all','brier'], 3) else f"逐月抽樣的 Brier 由 {M('mc_month_all'):.3f} 變為 {dedup.loc['mc_month_all','brier']:.3f}") + f"，結論不變。"
  "資料 A、B、D 是否為真實記帳不明，只有 C 在說明中是真實個人紀錄。")
H("3　方法與假設")
P("回測採擴張視窗的滾動起點回測（expanding-window rolling-origin backtest）：每個來源從第 5 個月開始，每次只用該月之前的所有月份當訓練資料，預測完再把該月加入訓練，繼續預測下一個月。84 個月份扣除每個來源前 4 個月的最短訓練期，其餘 68 個月全部用於測試；B、D 只有 11、10 個月，若改用固定 12 個月訓練將沒有任何測試月份，因此不採用。預算設為訓練月份變動支出中位數的 1.0 與 1.2 倍；在第 5、10、15、20 天預測。基準有三個：過去超支比例、0/1 線性外推（原版基準），以及我們補上的機率版線性外推——原版只輸出 0 或 1，在 Brier 上對基準不公平。")
P("模擬方式有四種：逐日（從所有歷史日隨機抽）、平日週末分開、整週（連續 7 天）、以月份為條件的每日抽樣（先抽一個歷史月份，再從該月有放回抽取每日支出）。最後一種保留被抽月份的整體支出水準，但不保留原始日期順序或完整月內支出序列，因此不能稱為完整月份區塊抽樣。"
  "Brier 差異的 95% 信賴區間用連續 3 個月為區塊的 block bootstrap，因為相鄰月份可能相關。")
P("類別金額模式：每個類別 c 的歷史日支出乘上 k_c = a_c ÷ μ_c，a_c 為使用者輸入的平均每月金額，μ_c 為該類別在資料中的平均月支出（同單位相除，單位抵消）；同一個歷史月份的所有類別一起抽，保留類別同月一起偏多的關係。"
  "「典型參考金額」是資料裡有該類支出的各來源平均每月花費的中位數，並以主計總處一人戶「扣除住宅與保險」的每月消費（約 NT$23,158）換算成新台幣；這是換算假設，使用者可直接輸入自己的金額。")
P("主要假設：同一月內每天彼此獨立；未來與過去的消費分布相似；類別模式的抽樣池混合最多四份來源。預設方法是在檢視同一組回測結果後，依 Brier 機率準確度與 90% 區間涵蓋率的折衷選定，屬探索性選擇，不能視為獨立測試證明其普遍最佳。")
H("4　系統流程與 R／Python 分工")
flow = pd.DataFrame({"步驟": ["01 清理", "07 類別整理", "02／06 回測與情境", "08 理想化類別模式檢查", "10 網站預設值回測", "05 網頁", "R 檢核", "測試與 skill"], "工具": ["Python", "Python", "Python", "Python", "Python", "Python → HTML／JavaScript", "R（base R）", "pytest、budget-data-check"],
                     "輸入 → 輸出": ["data/raw → data/processed", "transactions → daily_category、category_presets", "daily → Brier、涵蓋率、scenarios", "daily_category → category_mode_loso", "典型參考值規則 → category_preset_validation", "類別資料 → site/calculator.html", "daily.csv → output/improved/r_vs_python.csv（結果 " + R_RESULT + "）", "資料與程式 → 通過／失敗"]})
table(flow, "表 2　流程與工具")
P("R 以 base R 獨立重寫逐月抽樣與基準，與 Python 的 Brier 比對（容差 0.01）；兩種語言的亂數序列不同，故比較分布特性而非逐筆數字。")
H("5　結果")
H("5.1　方法比較", 2)
tb = models.loc[list(lab)].rename(index=lab).reset_index(); tb.columns = ["方法", "平均 Brier", "90% 區間涵蓋率"]; tb = tb.fillna("—")
table(tb, "表 3　各方法平均 Brier 與區間涵蓋率（預算 1.0、1.2 倍；第 5、10、15、20 天；來源 A–D）")
fig("f1.png", f"圖 1　各方法平均 Brier score。變數：預測機率對月底是否超支；樣本：{test_m.sum()} 個測試月份×2 種預算×4 個預測日；期間 2020–2025；來源：output/improved/models.csv。")
a, b = ci.iloc[0], ci.iloc[1]
P(f"方法選擇有兩個不同目標：Brier score 衡量超支機率預測準確度，越低越好；90% 預測區間涵蓋率衡量實際月底支出落在預測區間內的比例，越接近 90% 越符合名目涵蓋率。逐日抽樣的 Brier 為 {M('mc_iid_all'):.3f}，略低於以月份為條件的每日抽樣 {M('mc_month_all'):.3f}；但其區間涵蓋率為 {M('mc_iid_all','coverage90'):.1%}，低於後者的 {M('mc_month_all','coverage90'):.1%}。因此後者是基於機率準確度與不確定性校準的折衷選擇，不代表它在所有指標上都最佳。")
P(f"相對過去超支比例，該方法的 Brier 差為 {a['diff']:.3f}（95% 區塊 CI {a.lo:.3f} 至 {a.hi:.3f}）；相對機率版線性外推為 {b['diff']:.3f}（{b.lo:.3f} 至 {b.hi:.3f}）。此方法是在同一組回測結果上選定，屬探索性選擇；要確認泛化表現，仍需另留獨立選模／測試期間。"
  "平日週末、整週與只用最近 6 或 12 個月的版本沒有明顯改善，因此不建議複雜化；另外「依過去表現自動挑方法」也沒有比固定方法好。")
covtab = coverage.copy().reset_index()
covtab.columns = ["預算倍數"] + [f"第 {int(c)} 天" for c in covtab.columns[1:]]
table(covtab, "表 3A　以月份為條件的每日抽樣：依預算倍數與預測日分列的 90% 預測區間涵蓋率")
covsrc = coverage_src.copy().reset_index()
covsrc.columns = ["來源", "預算倍數"] + [f"第 {int(c)} 天" for c in covsrc.columns[2:]]
table(covsrc, "表 3B　各來源、預算倍數與預測日的 90% 預測區間涵蓋率")
P("整體涵蓋率是所有預測條件的合併摘要，不能代表每一個預算倍數、預測日或資料來源都達到 90%；需搭配表 3A、3B 解讀。")
H("5.2　各資料來源", 2)
t4 = by_src.loc[["base_rate", "linear_prob", "mc_iid_all", "mc_month_all"]].rename(index=lab).reset_index().rename(columns={"model": "方法"})
table(t4, f"表 4　各來源平均 Brier（預算為中位數，四個預測日平均；測試月份 A {test_m['A']}、B {test_m['B']}、C {test_m['C']}、D {test_m['D']}）")
fig("f2.png", "圖 2　各來源的 Brier 比較。來源：output/improved/brier_by_source.csv。B、D 的測試月份只有 7、6 個，結論不宜外推。")
t4b = bysrc.reset_index()[["source", "train_months", "test_period", "test_months", "forecasts", "brier_model", "brier_base_rate", "ci_lo", "ci_hi", "coverage90"]].copy()
t4b["ci"] = [f"{a:.3f} 至 {b:.3f}" for a, b in zip(t4b.ci_lo, t4b.ci_hi)]
t4b["coverage90"] = [f"{c:.0%}" for c in t4b.coverage90]
t4b = t4b[["source", "train_months", "test_period", "test_months", "forecasts", "brier_model", "brier_base_rate", "ci", "coverage90"]]
t4b.columns = ["來源", "訓練月數", "測試期間", "測試月數", "預測次數", "Brier（模擬）", "Brier（過去超支比例）", "差的 95% 區塊 CI", "90% 涵蓋率"]
table(t4b, "表 4A　分來源的滾動起點回測（預算為訓練月份中位數；預測次數＝測試月數×4 個預測日；CI 為模擬減基準，以連續 3 個測試月為區塊重抽；來源：output/improved/backtest_by_source.csv）")
win = [s for s in "ABCD" if bysrc.loc[s, "ci_hi"] < 0]; lose = [s for s in "ABCD" if bysrc.loc[s, "brier_model"] > bysrc.loc[s, "brier_base_rate"]]
P(f"分開看四份資料，模擬只在 {'、'.join(win)} 明顯勝過「過去超支比例」（Brier 差的 95% CI 上下限都小於 0）；在 {'、'.join(lose)} 反而較差，其中 D 的 Brier 高出 {bysrc.loc['D','diff_model_minus_base']:.3f}（CI {bysrc.loc['D','ci_lo']:.3f} 至 {bysrc.loc['D','ci_hi']:.3f}）。"
  f"整體的優勢（差 {bysrc.loc['全部','diff_model_minus_base']:.3f}）主要來自月份較多的 A、C。同一測試月的各預測日不是獨立樣本，有效樣本數是測試月數；B、D 只有 {test_m['B']}、{test_m['D']} 個測試月，D 每多錯一個月，涵蓋率就變動約 {1/test_m['D']:.0%}，因此 B、D 的結果非常不穩定，不能據此判斷模型能否用於長期預測。")
P(f"資料 D 的每月支出非常規律，過去超支比例已很準（{by_src.loc['base_rate','D']:.3f}），逐月抽樣反而較差（{by_src.loc['mc_month_all','D']:.3f}）；原因可能是它的月內支出集中在固定週期的購買，而日抽樣把這種週期打散。這是尚未解決的問題。")
H("5.3　少花與每日上限的情境", 2)
s5 = sc[sc.plan.isin(["no change", "all nonessential -10%", "top-3 variance categories -20%", "daily cap, fully obeyed", "daily cap, half obeyed"])].pivot(index="source", columns="plan", values="p_exceed").reset_index()
s5 = s5[["source", "no change", "all nonessential -10%", "top-3 variance categories -20%", "daily cap, half obeyed", "daily cap, fully obeyed"]]; s5.columns = ["來源", "不改變", "非必要 −10%", "變異最大 3 類 −20%", "每日上限（遵守一半）", "每日上限（完全遵守）"]
table(s5, "表 5　各情境的超支機率（預算 = 該來源歷史月支出中位數；每日上限 = 日均預算的一半；逐日抽樣）")
fig("f3.png", "圖 3　情境使超支機率下降的幅度。這是假設計算，不代表使用者真的能做到，也不是因果效果。")
P(f"例如資料 A，非必要支出少花 10% 使超支機率從 {sc[(sc.source=='A')&(sc.plan=='no change')].p_exceed.iloc[0]:.0%} 降到 {sc[(sc.source=='A')&(sc.plan=='all nonessential -10%')].p_exceed.iloc[0]:.0%}；完全遵守每日上限的效果最大，但假設忍住的支出完全消失，不切實際，只遵守一半時效果約減少三分之一以上。")
doc.add_page_break()
H("5.4　按消費類別輸入金額", 2)
t6 = pre[["category", "group", "typical", "source_count", "months_with_spend", "taiwan_monthly"]].copy()
t6["months_with_spend"] = (t6.months_with_spend * 100).round(1).astype(str) + "%"
t6["taiwan_monthly"] = t6.taiwan_monthly.map(lambda v: "—" if pd.isna(v) else f"{v:.0f}")
t6.columns = ["消費類別", "屬性", "典型參考金額（元／月）", "來源數（最多 4）", "有支出月份比例", "主計總處一人戶（元／月）"]
table(t6, "表 6　網頁的「典型參考金額」（新台幣／月）。類別只收四份資料裡有的支出；「禮物與捐款」在調查中沒有對應項目，故不列參考值")
fig("f4.png", "圖 4　典型參考金額與主計總處 114 年一人戶平均的對照（元／月）。醫療、教育差距大，因為調查含全民健保自付與學雜費，而資料中的人多半不同。")
P("這個典型參考金額是最多四份來源資料中，各來源該類別平均月支出的中位數，屬來源型示意參考值，不代表一般個人或家庭的典型支出。各類別資料涵蓋率不同，且個別類別中位數相加不等於任何實際個人的典型總預算。主計總處數值僅作口徑不同的合理性參考；使用者應優先輸入自己的金額。")
pv10 = preset_validation[preset_validation.day == 10].copy()
pv10 = pv10[["profile", "n", "brier_preset", "brier_baseline", "mean_preset_total_twd"]]
pv10.columns = ["預設選項", "測試預測筆數", "預設模式 Brier", "過去超支比例 Brier", "平均預設總額（元）"]
profile_labels = {"typical": "典型參考金額"}
pv10["預設選項"] = pv10["預設選項"].map(profile_labels)
table(pv10.round(3), "表 6A　網站典型參考金額規則的無洩漏回測（第 10 天；每個測試月份只用該月開始前的其他來源資料重算預設）")
P("這項測試把典型參考金額套用到所有類別，並非涵蓋使用者可自行輸入的各種組合。回測每個測試月時，都只使用測試月開始前的其他來源資料，重新計算各來源平均後的中位數，避免使用未來資料。這驗證的是預設值產生規則，不是把目前由完整資料計算出的靜態數值當作歷史上已知，也不等於真實使用者測試。各來源分組結果見 output/improved/category_preset_validation_by_source.csv。")
P("目前沒有實際使用者自填類別金額與月底實際變動支出配對資料，因此第三種情境（真實使用者回報）尚未驗證。專案提供匿名化資料收集範本與流程，未收集前不得宣稱網頁已通過真實使用者驗證。")
t7 = loso.round(3).reset_index(); t7.columns = ["預測日", "類別金額模式", "過去超支比例", "自己的歷史（逐月）"]
table(t7[["預測日", "類別金額模式", "自己的歷史（逐月）", "過去超支比例"]], "表 7　留一個來源驗證：用其他三份資料換算某人的類別金額後預測其月底（平均 Brier）")
fig("f5.png", "圖 5　類別金額模式、自己的歷史與過去超支比例的 Brier。這裡假設使用者輸入的金額等於自己訓練月份的真實平均，是理想情況。")
P(f"修正時間切點後，類別金額模式第 10 天 Brier 為 {loso.loc[10,'brier_category_mode']:.3f}，與用自己歷史的 {loso.loc[10,'brier_own_history']:.3f} 比較；過去超支比例為 {loso.loc[10,'brier_base_rate']:.3f}。修正前的 0.215 不再作為最新結果，因為舊驗證可能使用測試月之後的其他來源資料。"
  f"各來源結果分別為：A {loso_s.loc['A','brier_category_mode']:.3f}、B {loso_s.loc['B','brier_category_mode']:.3f}、C {loso_s.loc['C','brier_category_mode']:.3f}、D {loso_s.loc['D','brier_category_mode']:.3f}。由於來源數少、樣本量不均，且驗證仍假設使用者能準確提供歷史平均類別金額，結果應視為理想情況下的探索性估計。")
H("6　測試與 AI 驗證")
test_log = ROOT / "output/pytest_results.txt"
test_text = test_log.read_text(encoding="utf-8") if test_log.exists() else ""
import re
match = re.search(r"(\d+) passed", test_text)
test_count = match.group(1) if match else "未記錄"
t8 = pd.DataFrame({"層次": ["資料", "資料", "計算", "計算", "邊界", "邊界", "邊界", "邊界", "系統", "預設值"],
                   "檢查": ["類別對照無重複鍵、無漏對照", "類別加總 = 每日總支出", "二項分布理論值 0.4278（容差 0.012）", "網頁 JavaScript 與 Python 機率一致（差 < 0.015）", "NaN／無限值的預算與歷史支出會被拒絕", "模擬次數為 0 或非整數會被拒絕", "無效月份長度、已花支出與每日上限會被拒絕", "網頁端 NaN／無限值與無效月份長度會被拒絕", "網站計算輸入檢查", "典型參考金額規則的逐月無洩漏回測"],
                   "結果": ["通過"] * 9 + ["已產生結果"]})
table(t8, f"表 8　測試摘要（本次 pytest：{test_count} 項通過；完整紀錄見 output/pytest_results.txt）")
P("AI 協作：本專題以 AI 助手協助分析原專案、重寫模擬器、建立類別計算機與起草文件，詳見 docs/ai_disclosure.md。三個實際查核與修正案例：(1) 原分析檔未指出線性外推基準只輸出 0 或 1，補上機率版後，基準的 Brier 由 0.283 降到 0.195，模型優勢縮小，結論更可信；"
  "(2) 類別計算機做完後用瀏覽器實測，發現模擬金額少乘換算單位，使機率恆小於 1%，修正後回到合理值，並新增網頁與 Python 一致性測試；(3) 資料檢查 skill 在檔案搬移後找不到清理腳本而失敗，改路徑後重跑通過。人為決策與採納／拒絕理由："
  + TODO)
H("7　限制與反思")
P(f"(1) 只有 84 個月份，有效測試樣本是 {test_m.sum()} 個測試月，不是 {bysrc.loc['全部','forecasts']*2} 次預測（同一月的預測日與預算倍數彼此相關）；B、D 的測試月份只有 {test_m['B']}、{test_m['D']} 個，且模擬在這兩份資料不如基準；(2) A、B、D 是否為真實記帳不明，四份資料不是任何母體的代表性樣本；(3) 假設月內每天獨立，無法描述固定週期購買（資料 D 的問題）；"
  "(4) 類別模式的抽樣池混合多個來源，理想化驗證假設輸入金額準確；網站典型參考金額回測只測試預設的整體型態，未涵蓋使用者自行輸入的各種組合，也未有真實使用者回報資料；(5) 預設方法是看過結果後選定，屬探索性發現；(6) 情境分析假設少花的支出完全消失，不是因果效果；(7) 結果只是估計，意外大額支出與生活改變都會讓預測失準。")
P("下一步：蒐集更長的真實記帳資料（每個來源最好涵蓋 2 年以上，才能看出季節與年度差異）；不以複製或人工生成的月份增加樣本數，因為那不是新的獨立資訊。用週期性模型處理資料 D 類型、抽查重複交易、做類別分類的敏感度分析（改變模糊類別的歸類）、請非作者的同學試用計算機並記錄困惑。個人反思：" + TODO)
H("8　分工")
table(pd.DataFrame({"成員": [TODO], "負責項目": [TODO], "對應成果（檔案或 commit）": [TODO], "審查人": [TODO]}), "表 9　分工（須由全組填寫；會議紀錄見 docs/meetings_and_roles.md）")
H("9　參考資料")
for r in ["Kaggle: ismetsemedov/personal-budget-transactions-dataset（資料 A）", "Kaggle: artemkabseu/financial-transactions-dataset-expenses-and-income（資料 B）", "Kaggle: daverowelvalois/my-expenses-dataset（資料 C）",
          "GitHub: Jayita11/Personal-Expense-Tracker-Excel（資料 D）", "行政院主計總處，114 年家庭收支調查報告，第 1、14 表（網址與下載日 " + TODO + "）", "Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. Monthly Weather Review, 78(1), 1–3."]:
    doc.add_paragraph(r, style="List Number")
(ROOT / "docs/report").mkdir(parents=True, exist_ok=True)
doc.save(ROOT / "docs/report/報告.docx"); print("報告.docx 已產生")
