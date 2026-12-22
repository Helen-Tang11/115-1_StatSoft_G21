# 月中預算超支預測（Budget Simulator，G21）

115-1 程式設計與統計軟體　期末專題　G21

**問題**：月中依「本月已花多少」與歷史每日支出，預測本月**變動支出**會不會超出預算。這裡的「超支」不是「沒錢了」：不含收入、存款、房租等固定支出；剛好等於預算不算超支。

**功能範圍**：Python 完成資料清理、滾動起點回測、情境分析、圖表、報告與網頁資料；R（base R）獨立重寫逐月抽樣並與 Python 比對；網頁計算機給出超支機率。不包含：預測收入、跨月存款規劃、個人化消費建議。

**示範入口**

| 項目 | 位置 |
|---|---|
| 網頁計算機 | `site/calculator.html`：填本月預算、今天日期、到今天已經花了，即得超支機率、月底支出 90% 區間與分布圖。可展開「類別（選填）」，勾選類別並填**本月預計**在該類別的總金額，或新增自訂類別。雙擊即可開啟，不需要伺服器 |
| 組別首頁 | 【G21/index.htm 網址】 |
| 報告 | `docs/report/報告.docx`、`報告.pdf`（網站版檔名 `G21_Report.docx`／`.pdf`） |
| 簡報 | 【G21_Slides.pptx／.pdf 連結】 |
| 影片與字幕 | 【Google 雲端硬碟連結】；字幕 `G21_Video.srt` |

## 成員與分工

| 成員 | 負責 | 審查人 |
|---|---|---|
| 【姓名】 | 【例如：資料清理、授權查核、GitHub】 | 【姓名】 |
| 【姓名】 | 【例如：R 交叉檢核】 | 【姓名】 |
| 【姓名】 | 【】 | 【姓名】 |
| 【姓名】 | 【】 | 【姓名】 |

會議紀錄與詳細分工：`docs/meetings_and_roles.md`。

## 資料夾

| 路徑 | 內容 |
|---|---|
| `site/` | `template.html`（網頁樣版）、`calculator.html`（由 `05_build_site.py` 產生的計算機） |
| `python/` | `01_clean`（清理）、`02`–`04`（原版回測、情境、圖）、`05_build_site`、`06_improved_analysis`（第二版回測與情境）、`07_category_data`（消費類別與典型參考金額）、`08_category_mode_check`（類別模式的留一來源驗證）、`09_make_report`（產生報告）、`10_validate_category_presets`（典型參考金額的無洩漏回測）、`11_backtest_by_source`（分來源的滾動起點回測摘要）、`budget_sim.py`（核心函式）、`improved_backtest.py`（回測） |
| `R/` | `backtest.R`（原版交叉檢核）、`check.R`（獨立重寫逐月抽樣，與 Python 比對） |
| `data/` | `raw/`（原始檔，唯讀）、`category_map.csv`（必要／非必要對照）、`consumption_category_map.csv`（消費類別對照）、`benchmark/`（主計總處 114 年家庭收支調查）、`processed/`（**不上傳**，由 `01_clean.py` 重建） |
| `output/`、`output/improved/` | 原版與第二版的結果表與圖 |
| `docs/` | 報告、AI 揭露、資料字典、測試紀錄、修正紀錄、skill 執行紀錄、`README_v1_original.md`（第一版說明） |
| `tests/`、`.claude/skills/` | 95 項自動測試；資料檢查 skill（`budget-data-check`） |

## 資料來源與授權

| 代號 | 來源 | 授權 | 下載日 | SHA-256 前 16 碼 | 公開 repo |
|---|---|---|---|---|---|
| A | [Kaggle ismetsemedov〈Personal Budget Transactions Dataset〉](https://www.kaggle.com/datasets/ismetsemedov/personal-budget-transactions-dataset) | Apache 2.0 | 【待填】 | `283c388833b83cfb` | 附原始檔 |
| B | [Kaggle artemkabseu〈Financial Transactions Dataset (Expenses & Income)〉](https://www.kaggle.com/datasets/artemkabseu/financial-transactions-dataset-expenses-and-income) | CC0 | 【待填】 | `549d1e590ac4b88f` | 附原始檔 |
| C | [Kaggle daverowelvalois〈My Expenses Dataset〉](https://www.kaggle.com/datasets/daverowelvalois/my-expenses-dataset) | Other，說明未載明條件 | 【待填】 | `b80fb69e7dff3f49` | **不附**，見下方取得方式 |
| D | [GitHub Jayita11/Personal-Expense-Tracker-Excel](https://github.com/Jayita11/Personal-Expense-Tracker-Excel/blob/main/Dataset.xlsx) | 未標示授權 | 【待填】 | `0e5daa7b2597339b` | **不附**，見下方取得方式 |
| 換算基準 | [行政院主計總處 114 年家庭收支調查報告](https://ws.dgbas.gov.tw/win/fies/a11.asp?year=114)，第 1、14 表 | 政府資料開放授權條款【請確認】 | 【待填】 | `dc05492e65ecf894`、`229a110fb9089dfd` | 附檔 |

A 的授權說明與修改紀錄見 `data/raw/NOTICE.md`；欄位說明見 `docs/data_dictionary.md`；授權清單見 `docs/licenses.md`。

**資料 C、D 的取得方式**（不得重新散布，公開 repo 中沒有這兩個檔案）：

1. 從上表連結下載：C 為 Kaggle 的 `Expenses.xlsx`，D 為 GitHub 的 `Dataset.xlsx`。
2. 改名後放進 `data/raw/`：`Expenses.xlsx` → `C_expenses_PHP_2020_2022.xlsx`；`Dataset.xlsx` → `D_income_expense_2021.xlsx`。
3. 用 PowerShell 確認是同一版本：`Get-FileHash data\raw\C_expenses_PHP_2020_2022.xlsx`，前 16 碼應與上表相同。

拿不到 C、D 時：公開的 A、B 仍可執行清理與資料檢查，但回測與網頁數字會不同，請勿與本 README 的數值直接比較。

**計算機的資料提醒**：`site/calculator.html` 內嵌由四份資料彙整的「各類別每日支出（已標準化）」，其中含由 C、D 彙整的數值。公開網頁前須向教師確認，或改為只用 A、B（重新執行 `07_category_data.py` 與 `05_build_site.py`）。

## 環境

| 項目 | 版本 |
|---|---|
| 作業系統 | Windows 11（主要重跑）；Linux（開發與完整重跑） |
| Python | 3.13（建議）；Windows 也測過 3.15.2。套件版本見 `requirements.txt` |
| R | 4.6.1；只用 base R，不需安裝套件。`sessionInfo()` 存於 `output/improved/R_sessionInfo.txt` |
| Node.js | 只有網頁 JavaScript 的測試需要；沒有 Node.js 時這幾項測試會自動略過 |
| 網路 | 執行不需要網路、API 金鑰或付費服務；本專案沒有任何密鑰，不需要 `.env`。網頁字型來自 Google Fonts，離線時改用系統字型，不影響計算 |

## 安裝與執行（Windows PowerShell，在本資料夾內）

第一次使用，逐行執行：

    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

之後每次開啟新的終端機，先啟用環境（提示字元前出現 `(.venv)` 才算成功）：

    .\.venv\Scripts\Activate.ps1

完整重跑（約 2–3 分鐘；任何一步失敗就停止）：

    .\run_all.bat

macOS／Linux：`python3 -m venv .venv`、`source .venv/bin/activate`、`bash run_all.sh`。

`run_all` 的順序：清理 → 資料檢查 skill（有 FAIL 就中止）→ 原版回測、情境、圖 → 第二版分析 → 分來源回測摘要 → 消費類別 → 類別模式驗證 → 典型參考金額回測 → 產生網頁 → 測試 → 產生報告 → R 檢核（有安裝 R 時）。

注意：`09_make_report.py` 每次都會重新產生 `docs/report/報告.docx`，直接在 Word 修改的內容會被覆蓋；要改報告請改腳本。

只想看計算機：直接開 `site/calculator.html`。

R 檢核（請在**專案根目錄**執行，否則找不到檔案）：

    Rscript R/check.R
    Rscript R/backtest.R

在 RStudio：先 `setwd("本資料夾的完整路徑")`，再 `source("R/check.R")`、`source("R/backtest.R")`。不要直接從壓縮檔裡開啟 R 檔，工作目錄會變成暫存資料夾，結果存不下來。

## 最小示例與預期結果

| 檢查 | 怎麼做 | 預期結果 | 容差 |
|---|---|---|---|
| 測試 | `python -m pytest tests -q` | `95 passed`（約 2 秒；沒有 Node.js 時部分略過） | 必須全部通過 |
| 資料檢查 | `python .claude/skills/budget-data-check/scripts/check_data.py` | 結論「可以進行分析」，FAIL 0 | FAIL 必須為 0 |
| 清理 | `python python/01_clean.py` | 每日表 2,555 列、84 個來源月份 | 完全相同 |
| 回測 | `run_all` 後看 `output/improved/models.csv` | `mc_month_all` 平均 Brier 0.169、90% 區間涵蓋率 0.908 | 同一環境重跑完全相同；換電腦或套件版本 ±0.01 |
| 分來源回測 | 看 `output/improved/backtest_by_source.csv` | 測試月數 A 28、B 7、C 27、D 6，共 68 | 完全相同 |
| 計算機 | 預算 33,000、日期 2026-12-15、已花 16,000，不勾任何類別，不按「重新模擬」 | 超支機率 32%，簡單外推 33,067（判定會超支） | 完全相同 |
| R 檢核 | `Rscript R/check.R` | 第 5、10、15、20 天 4 組全部 `pass = TRUE`（R 4.6.1：0.221、0.214、0.180、0.169；Python：0.220、0.214、0.180、0.168） | 逐月抽樣 Brier 差 < 0.01；過去超支比例 Brier 差 < 0.001 |

## 計算機怎麼算

1. 每次模擬先抽一個歷史月份，再從該月有放回地抽取每日支出，補滿本月剩下的天數；月底總額＝已花金額＋抽出的未來支出。重複 10,000 次。這是「以月份為條件的每日 bootstrap」，保留月份整體支出水準，但不保留原始日期順序。
2. 類別金額是使用者預計**本月**在該類別的總支出：各類別的歷史日支出乘上「你填的金額 ÷ 該類別在資料中的平均月支出」，同一歷史月份的所有類別一起抽。類別金額**不會**加進「到今天已經花了」。沒有勾選的類別沿用「典型參考金額」（最多四份來源中，各來源該類別平均月支出的中位數，以主計總處 114 年一人戶扣除住宅與保險的月消費約 NT$23,158 換算成新台幣，為換算假設）。自訂類別的金額依各類別平均月支出比例分攤，作為代理。
3. 超支機率＝月底總額**嚴格大於**預算的比例。「接下來非必要支出少花 10%」會把未來的非必要支出乘以 0.9。

## 亂數與模擬次數

| 程式 | 種子 | 每次預測的模擬次數 |
|---|---|---|
| `02_backtest.py` | 20251203（再依來源、月份、預測日、預算倍數組合） | 5,000 |
| `03_scenarios.py` | 20251203 | 20,000 |
| `improved_backtest.py`（第二版回測，06 與 11 共用） | 20251203（再依來源、月份、預測日、預算倍數組合） | 3,000；區塊 bootstrap 信賴區間 4,000 次、區塊長度 3 個月 |
| `06_improved_analysis.py`（情境） | 1（再依來源組合） | 20,000 |
| `R/check.R` | `set.seed(20251203)` | 3,000 |
| 網頁計算機 | 20251203，按「重新模擬」後加 1 | 10,000 |

R 與 Python 的亂數產生器不同，相同種子也不會得到相同序列，所以兩邊只比對到容差內。

## 主要結果（詳見報告）

- 回測採擴張視窗的滾動起點回測：每個來源從第 5 個月起，只用之前的月份訓練；84 個月扣除每個來源前 4 個月後，68 個月全部用於測試。
- 逐月抽樣平均 Brier 0.169、90% 區間涵蓋率 91%；機率版線性外推 0.195；過去超支比例 0.224。逐日抽樣 Brier 0.167，但涵蓋率只有 86%。
- 分來源看（`output/improved/backtest_by_source.csv`，預算＝中位數）：模擬在 A、C 明顯勝過「過去超支比例」，在 D 明顯較差，B 只有 7 個測試月無法判斷。整體優勢主要來自 A、C。
- 有效樣本數是 68 個測試月，不是預測次數；同一月的預測日與預算倍數彼此相關。
- 類別金額模式（留一個來源驗證、逐測試月時間切點）第 10 天 Brier 0.225，自己的歷史 0.214，過去超支比例 0.247。這是假設使用者填的金額準確的理想情況。
- 預設方法是看過同一組回測結果後選定，屬探索性選擇。

## 測試方法

- `tests/test_budget.py`：資料完整性、已知答案（例如二項分布理論值）、邊界與錯誤輸入。
- `tests/test_input_validation_round2.py`：NaN、無限大、負數、不合理的月份長度與模擬次數；網頁 JavaScript 的輸入檢查。
- `tests/test_v2_and_categories.py`：第二版回測、時間切點、類別模式、網頁與 Python 一致性、類別金額規則、分來源回測使用所有符合條件的月份。
- `tests/test_skill_data_check.py`：資料檢查 skill 能放行正常資料、擋下故意做壞的資料。
- 測試紀錄：`docs/test_report.md`；skill 執行紀錄：`docs/skill_usage_log.md`；修正紀錄：`docs/category_logic_fix_2026-12-22.md`、`docs/backtest_by_source_2026-12-22.md`。

## 獨立重跑紀錄

| 日期 | 測試者 | 環境 | 版本 | 指令 | 結果與修正 |
|---|---|---|---|---|---|
| 2026-12-07 | 【姓名】 | Windows 11、Python 3.15.2、PowerShell | 第一版 | 依 README 逐行執行 | `01_clean.py` 輸出與原始執行完全相同 |
| 2026-12-22 | 【姓名】 | Windows 11、R 4.6.1、RStudio | v16 | `source("R/check.R")` | 4 組全部在容差內；第一次從壓縮檔內開啟導致結果無法存檔，改用 `setwd` 後重跑 |
| 【日期】 | 【非主要作者姓名】 | 【環境】 | `final-v1.0`（commit【SHA】） | 從 GitHub 下載到全新資料夾，依本 README 重跑 | 【結果；失敗時寫出如何修正】（範本：`docs/independent_reproduction_template.md`） |

## 已知問題

| 狀況 | 解法 |
|---|---|
| PowerShell 輸入 `python` 沒有任何反應 | Microsoft Store 的捷徑攔截了指令：改用 `py`，或到「設定 → 應用程式 → 進階應用程式設定 → 應用程式執行別名」關閉 python.exe 與 python3.exe |
| `Activate.ps1` 無法執行（running scripts is disabled） | 先執行 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| 啟用環境時找不到 `.venv` | 確認終端機位於專案資料夾，且前面的 `.\` 沒有省略 |
| `run_all.sh` 無法在 PowerShell 執行 | Windows 請改用 `run_all.bat` |
| Python 3.15 安裝套件失敗 | 改用不鎖版本的 `python -m pip install numpy pandas matplotlib scipy openpyxl pytest python-docx`，或改裝 Python 3.13 |
| 專案放在隨身碟或 exFAT 磁碟時 Git 出現 dubious ownership | 把專案移到 C 槽 |
| R 出現「無法開啟檔案 output/improved/r_vs_python.csv」 | 工作目錄不在專案根目錄（例如從壓縮檔直接開啟）。先解壓縮，再 `setwd("專案根目錄")` |
| 網頁出現「類別預計總額（已超過本月預算）」 | 這只是提醒，不是錯誤；計算仍會進行 |

## 限制

資料只有 84 個月份，有效測試樣本 68 個月；B、D 的測試月只有 7、6 個，且模擬在這兩份資料不如基準。A、B、D 是否為真實記帳不明，四份資料都不是台灣學生的代表性樣本。假設月內每天獨立。類別模式混合四個人的資料，驗證假設輸入金額準確。情境分析不是因果效果。未來需要每個來源涵蓋 2 年以上的真實記帳資料；不以複製或人工生成的月份增加樣本數。

## 交件版本

| 項目 | 內容 |
|---|---|
| 標籤 | `final-v1.0` |
| commit SHA | 【建立標籤後填入】 |
| ZIP 備份 | `115-1_StatSoft_G21_Final_v1.zip`（與標籤同版，不含資料 C、D 與 `data/processed/`） |
| 變更紀錄 | 第一版（2026-12-03）：逐日抽樣模擬、回測、網頁；第二版：機率版基準、逐月抽樣、區塊 bootstrap；第三版（2026-12-16）：消費類別計算機、類別模式驗證、報告產生；2026-12-21：時間切點修正、分條件涵蓋率；v15（2026-12-22）：類別金額改為「本月預計」、06 資料夾修正；v16（2026-12-22）：分來源回測與樣本數限制 |

程式授權：【例如 MIT，與 `docs/licenses.md` 一致】。AI 使用揭露：`docs/ai_disclosure.md`。
