# 每月預算模擬：月中就能預測這個月會不會超支嗎？

115-1 程式設計與統計軟體　期末專題（組別：＿＿＿　成員與分工：＿＿＿）

## 研究問題

**主問題：** 在月中某一天，根據本月已發生的支出和過去的消費紀錄，能多準確地預測「這個月會不會超出預算」？

- **基準方法：** (1) 線性外推：目前日均 × 當月天數；(2) 過去月份超支的比例
- **本專題方法：** 以歷史「日支出」做 bootstrap 蒙地卡羅模擬，算出超支機率、月底總支出區間與花完預算的日期
- **成功指標：** 依時間先後回測，用 Brier score 比較三種方法（越低越好），並檢查 90% 預測區間的實際涵蓋率

**延伸的情境分析（同一個模擬器）：**

| 提案中的問題 | 對應輸出 |
|---|---|
| 不同預算下多早會花完？非必要支出少 10% 能延後多久？ | `output/s1_budget_and_cut.csv`、圖 2 |
| 消費波動和偶發大額如何影響風險？哪種消費模式最危險？ | `output/s2_patterns.csv`、`s2_lump_sweep.csv`、圖 3 |
| 每天的上限該訂多少？ | `output/s3_daily_cap.csv` |
| 哪一類支出最影響每月結餘？ | `output/s4_variance_by_category.csv`、圖 4 |

## 主要結果（預算 = 過去月份中位數，4 份資料合併，68 個測試月份）

| 預測日 | 過去超支比例 | 線性外推 | 蒙地卡羅 | 蒙地卡羅 − 線性（95% CI） | 90% 區間涵蓋率 |
|---|---|---|---|---|---|
| 第 5 天 | 0.246 | 0.412 | **0.213** | −0.198（−0.296, −0.101） | 0.90 |
| 第 10 天 | 0.246 | 0.368 | **0.211** | −0.157（−0.238, −0.076） | 0.85 |
| 第 15 天 | 0.246 | 0.338 | **0.181** | −0.157（−0.233, −0.082） | 0.84 |
| 第 20 天 | 0.246 | 0.221 | **0.168** | −0.052（−0.109, 0.004） | 0.87 |

（表中數字為 Brier score。信賴區間把各測試月份視為獨立，同一人連續月份之間可能有相關，區間可能偏窄。）

## 資料

| 代號 | 原始檔名 | 期間（完整月份） | 幣別 | SHA-256（前 16 碼） |
|---|---|---|---|---|
| A | `11 march 2025.csv` | 2022-07 – 2025-02（32 個月） | 不明 | `283c388833b83cfb` |
| B | `Expenses_clean.csv` | 2025-01 – 2025-11（11 個月） | BYN | `549d1e590ac4b88f` |
| C | `Expenses.xlsx` | 2020-02 – 2022-08（31 個月） | PHP | `b80fb69e7dff3f49` |
| D | `Dataset.xlsx` | 2021-01 – 2021-10（10 個月） | 不明 | `0e5daa7b2597339b` |

| 代號 | 提供者與網址 | 下載日 | 版本 | 授權 | 可否重新散布 |
|---|---|---|---|---|---|
| A | Kaggle `ismetsemedov`〈Personal Budget Transactions Dataset〉 https://www.kaggle.com/datasets/ismetsemedov/personal-budget-transactions-dataset | 待補 | 待補 | Apache 2.0（查核日 2026-12-03） | **可**：須註明出處、附授權說明並標示修改（見 `data/raw/NOTICE.md`） |
| B | Kaggle `artemkabseu`〈Financial Transactions Dataset (Expenses & Income)〉 https://www.kaggle.com/datasets/artemkabseu/financial-transactions-dataset-expenses-and-income | 待補 | 待補 | CC0: Public Domain（查核日 2026-12-03） | **可**：仍註明出處 |
| C | Kaggle `daverowelvalois`〈My Expenses Dataset〉 https://www.kaggle.com/datasets/daverowelvalois/my-expenses-dataset | 待補 | 待補 | Kaggle 標示 "Other"；資料說明未載明使用條件（查核日 2026-12-03） | **否**：僅課堂分析使用，公開 repo 只放連結 |
| D | GitHub `Jayita11/Personal-Expense-Tracker-Excel` https://github.com/Jayita11/Personal-Expense-Tracker-Excel/blob/main/Dataset.xlsx | 待補 | commit 待補 | 未標示（repo 無 LICENSE 檔，也未註明資料來源） | **否**：預設保留所有權利，公開 repo 只放連結與下載說明 |

四份資料由四位不同上傳者提供，涵蓋不同國家與期間。

- C：上傳者說明為本人自 2020 年起以 Microsoft Excel 記錄的個人支出，用於管理財務與編列預算，是四份中唯一明確說明為真實記帳的資料。原始檔含消費地點（市、省、區域），本專題未使用這些欄位，處理後的資料也不包含。
- A、B、D：頁面未說明資料是真實記帳或合成資料，報告的限制一節已註明。

`data/raw/` 為唯讀原始檔，所有清理都由程式重跑產生。

**公開 repo 只包含 A、B 的原始檔。** C、D 未授權重新散布，已列入 `.gitignore`。重跑前請自行下載，並依下表改名後放入 `data/raw/`：

| 下載的檔名 | 改名為 |
|---|---|
| C：Kaggle 的 `Expenses.xlsx` | `C_expenses_PHP_2020_2022.xlsx` |
| D：GitHub 的 `Dataset.xlsx` | `D_income_expense_2021.xlsx` |

改名後可以用上表的 SHA-256 確認是不是同一版本。

**整合方式：** 四份資料來自不同的人、不同國家，沒有可以串接的欄位。整合靠兩件事：
1. `data/category_map.csv`：把各資料的類別對照到 `essential`（必要）、`nonessential`（非必要）、`fixed`（固定義務，如房租、還債；月初可預知，不列入變動支出）、`transfer`（借款、公務支出，非個人消費）、`income`（收入）。這是人工判斷，每列都寫了理由，可以修改後重跑。
2. 標準化：金額除以該來源每月變動支出的中位數（`daily.csv` 的 `total_norm`），讓不同幣別可以放在一起比較。回測時的預算一律只用「測試月份之前」的資料計算，不使用未來資訊。

清理前後的列數、0 元交易、被排除的不完整月份等紀錄見 `output/data_quality.csv`。

## 執行方式

環境：Python 3.13（套件版本見 `requirements.txt`）；R ≥ 4.0（只用 base R，不需安裝套件）。

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
bash run_all.sh            # 或依序執行下面幾行
python python/01_clean.py       # 清理 → data/processed/
python -m pytest tests -v       # 16 項測試
python python/02_backtest.py    # 回測 → output/backtest_*.csv
python python/03_scenarios.py   # 情境分析 → output/s1–s4
python python/04_figures.py     # 圖 → output/figures/
python python/05_build_site.py  # 互動網頁 → site/calculator.html
Rscript R/backtest.R            # R 獨立實作 + 與 Python 比較 → output/r_vs_python.csv
```

全部跑完約 10 秒。亂數種子固定為 `20251203`，同一台電腦重跑結果完全相同。

## 互動網頁 `site/calculator.html`

輸入預算、已花金額、日期，選一種消費習慣，就能看到超支機率、月底總支出的 90% 區間、預計花完的日期，以及每天還能花多少，另有「非必要支出少 10%」開關。

- 純前端 JavaScript，不需要伺服器，下載後直接用瀏覽器開啟即可（字型需要網路，離線時改用系統字型）。
- 由 `python/05_build_site.py` 把 `site/template.html` 加上四份資料的每日支出（約 2,500 天）組合產生。要改版面，請改 `template.html` 再重新產生。
- 計算核心位於 `// SIM-START` 和 `// SIM-END` 之間，測試 T14、T15 會用 Node 執行這段程式，跟 Python 版對答案。
- 要放進課程規定的 `G03/index.htm` 時，可以直接當首頁的「作品展示」區塊，或從首頁連結過去。

## R 與 Python 的分工

| 語言 | 任務 | 輸入 → 輸出 |
|---|---|---|
| Python | 清理、類別對照、每日表、回測、情境分析、圖 | `data/raw/` → `data/processed/`、`output/` |
| R | 從 `daily.csv` 開始，獨立重寫模擬與回測，並和 Python 的結果比較 | `daily.csv` → `r_backtest_summary.csv`、`r_vs_python.csv` |

R 和 Python 的亂數產生器不同，同一個種子不會得到相同的隨機序列。比較規則如下：
- 確定性的基準方法（線性外推、過去超支比例）兩邊必須完全相同。
- 蒙地卡羅的 Brier 差距必須小於 0.01。這個容差的依據：在 Python 中換一組種子重跑，各組的 Brier 最大差距為 0.0077。

## 測試

`tests/test_budget.py`：

| 編號 | 層次 | 內容 |
|---|---|---|
| T01–T05 | 資料 | 對照表無重複鍵；每天只出現一次且不缺日期；無負值；每日表加總 = 交易明細加總（合併沒有遺失或膨脹）；只保留完整月份 |
| T06–T10 | 計算 | 固定支出的確定性答案；二項分布理論值 P(Bin(30, 0.5) > 15) 對模擬值（容差 4 個標準誤）；已發生支出正確累加；減 10% 與每日上限；基準方法 |
| T11–T13 | 邊界 | 預算 ≤ 0、減幅超出 0–1、已過天數超過當月天數、空的或含負值的歷史資料都會報錯；月底最後一天 |

`tests/test_js_vs_python.py`（需要 Node.js）：

| 編號 | 內容 |
|---|---|
| T14 | 網頁 JS 版和 Python 版用相同輸入（4 種消費習慣、不同日期與預算、有無減 10%）計算超支機率，差距須小於 4 個標準誤。實測：A 0.407 對 0.409、B 0.435 對 0.431、C 0.456 對 0.461、D 0.432 對 0.441、A（減 10%）0.213 對 0.212 |
| T15 | JS 版的已知答案：固定支出剛好用完時不算超支、多 1 元就超支 |

R 腳本開頭另有 4 項已知答案檢查，不通過就停止執行。

## AI skill：資料合併檢查

`.claude/skills/budget-data-check/` 是本組的可重用 skill，在每次分析前檢查類別對照、合併列數、每日表與交易明細是否一致。發現問題（例如對照表重複鍵造成列數膨脹）就回報 FAIL 並停止整條流程。

- 說明文件：`SKILL.md`（用途、時機、輸入、步驟、輸出、禁止事項、驗證、失敗處理、啟用方式）
- 使用紀錄：`docs/skill_usage_log.md`，目前有兩次：正常資料（通過，5 項 WARN 待人判斷）、故意做壞的資料（4 個錯誤全部抓到）
- 自動測試：T16、T17
- `run_all.sh` 在清理資料後會自動執行這個檢查

## 限制

- **日與日獨立的假設**：模擬把每一天當作從歷史中獨立抽出。對 D 這種每月固定買同樣東西的資料，這個假設不成立：每月總額的實際標準差只有 81，模擬卻高估了波動，因此 D 的蒙地卡羅 Brier 反而比基準差。
- **分布不變的假設**：C 的支出隨時間明顯增加，A 也有波動，所以 90% 預測區間的實際涵蓋率只有 84–87%，略低於 90%。可以改用只取近期幾個月的「滑動視窗」來改善，這是下一步。
- **記帳完整性**：沒有交易的日子一律記為 0 元，假設使用者每一筆都有記錄。
- **時區**：A 的時間戳記為 UTC，無法換回當地時間，日期可能有一天的誤差。
- **類別判斷**：B 的 `Other`（含一筆 1,156）和 `Loan given` 的處理方式會影響結果。`Loan given` 已排除；`Other` 保守地歸為非必要支出。
- **樣本數**：B、D 分別只有 7 和 6 個測試月份，單一來源的結論不穩定，報告以 4 份合併的結果為主。
- **D 的資料性質**：消費過於規律，可能是半合成的教學資料。
- **因果解釋**：情境分析（減少 10%、每日上限）都是「如果照這個規則花錢」的模擬，不代表實際行為改變後一定會得到這個效果。
