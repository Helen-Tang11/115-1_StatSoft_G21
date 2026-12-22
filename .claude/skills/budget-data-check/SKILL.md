---
name: budget-data-check
description: 在預算模擬專題跑回測、情境分析或產生網頁之前，檢查類別對照表、合併列數、每日表與交易明細是否一致。使用時機：修改 category_map.csv、更換或新增原始資料、重跑 01_clean.py 之後，或有人說「檢查資料」「合併有沒有問題」時。
---

# 資料合併檢查（budget-data-check）

## 用途

本專題把四份不同來源的記帳資料，透過人工維護的 `data/category_map.csv` 合併成同一套類別，再整理成每日支出表。合併只要出一點錯（例如對照表的同一個鍵出現兩次、有類別漏了對照、某天的資料不見），後面的模擬照樣會跑出漂亮的圖，但數字是錯的。這個 skill 在分析「之前」把這類問題擋下來。

## 什麼時候用

- 修改了 `data/category_map.csv`
- 新增、替換或重新下載任何原始資料
- 重跑 `python/01_clean.py` 之後，進行 `02_backtest.py`、`03_scenarios.py`、`05_build_site.py` 之前
- 組員回報數字和之前不一樣，想先排除資料問題

不適用：檢查統計方法是否正確、模型假設是否合理、結論是否成立。這些要由人判斷。

## 輸入

| 參數 | 預設檔案 | 必要欄位 |
|---|---|---|
| `--map` | `data/category_map.csv` | `source`, `category_raw`, `group`（group 只能是 essential / nonessential / fixed / transfer / income） |
| `--daily` | `data/processed/daily.csv` | `source`, `date`, `essential`, `nonessential`, `total`, `month`, `days_in_month` |
| `--transactions` | `data/processed/transactions.csv` | `source`, `date`, `category_raw`, `detail`, `group`, `amount` |
| （自動） | `data/raw/` 四份原始檔 | 透過 `python/01_clean.py` 的讀檔函數載入 |
| `--report` | 不存檔 | 另存 Markdown 報告的路徑 |

## 執行步驟

1. 在專案根目錄執行 `python python/01_clean.py`，確定處理後的檔案是最新的。
2. 執行檢查並保存報告：
   ```bash
   python .claude/skills/budget-data-check/scripts/check_data.py --report docs/skill_runs/<日期>_<說明>.md
   ```
3. 看結束代碼與報告結論：
   - **0（可以進行分析）**：逐一閱讀每個 WARN，在 `docs/skill_usage_log.md` 寫下「保留／修正／排除」的決定和理由。
   - **1（停止分析）**：不得執行後續分析。依 FAIL 說明修正資料或對照表，回到步驟 1 重跑，直到沒有 FAIL。
   - **2（缺檔）**：先執行 `01_clean.py`。
4. 在 `docs/skill_usage_log.md` 新增一筆紀錄：日期、執行者、輸入、結果、人的判斷、後續動作。

## 檢查項目

| 編號 | 檢查 | 失敗代表什麼 | 等級 |
|---|---|---|---|
| C01 | 對照表有必要欄位 | 檔案格式錯誤 | FAIL |
| C02 | 對照表沒有重複的 (source, category_raw) | 合併會一對多、交易被重複計算 | FAIL |
| C03 | group 只用規定的五種值 | 拼錯的 group 會被當成「不是變動支出」而默默消失 | FAIL |
| C04 | 原始資料合併對照表後列數不變 | 列數膨脹 = 金額被重複計算 | FAIL |
| C05 | 每個原始類別都有對照 | 未對照的交易會被漏掉 | FAIL |
| C06 | 對照表沒有原始資料裡不存在的類別 | 可能是拼字錯誤，導致真正的類別沒對照到 | WARN |
| R01 | 金額沒有缺值或負值 | 原始資料損壞，或收入、支出符號混用 | FAIL |
| R02 | 0 元交易 | 可能漏填金額 | WARN |
| R03 | 同日、同類、同金額的交易 | 可能重複輸入（也可能是真的消費兩次） | WARN |
| D01–D06 | 每日表欄位齊全、每天一列、日期連續、無負值、total = 必要 + 非必要、只含完整月份 | 模擬抽樣的母體有誤 | FAIL |
| D07 | 每日表加總 = 交易明細中變動支出加總 | 清理過程遺失或多出金額 | FAIL |
| O01 | 單筆超過該來源每月中位數 30% 的交易 | 大額支出會主導風險估計，需確認真偽 | WARN |

## 輸出

- 終端機與（可選的）Markdown 報告：每項檢查的 PASS / WARN / FAIL 和說明，以及一句總結論。
- 結束代碼 0 / 1 / 2，可以接在 `run_all.sh` 或 CI 裡，有 FAIL 就中止整條流程。

## 禁止事項

- **有 FAIL 時，不得繼續分析或產生圖表**，也不得為了讓檢查通過而修改檢查門檻、刪除檢查項目。
- 不得自動刪除、修改或「修好」原始資料：`data/raw/` 是唯讀的，修正一律改對照表或清理程式，並留下 commit。
- 不得把 WARN 當成 PASS 略過不記錄；O01 的大額交易是否保留，必須由人決定並寫下理由。
- 本 skill 不判斷統計結論是否正確，報告通過不代表模擬結果可信。
- AI agent 使用本 skill 時，只能執行檢查和回報；修改 `category_map.csv` 之前要先經組員確認。

## 驗證方式（skill 本身怎麼知道有效）

- `examples/broken_category_map.csv` 與 `examples/broken_daily.csv` 是故意做壞的資料：B/Cafe 重複對照、刪掉 A/Sport、A 少一天、B 有一天為負。用它們執行時，必須回報 FAIL 並以代碼 1 結束，而且 C04 應指出膨脹 169 列（= B 的 Cafe 交易筆數）。
- `tests/test_skill_data_check.py` 自動驗證：正常資料 → 代碼 0；做壞的資料 → 代碼 1，且上述每個錯誤都被抓到。

## 失敗處理

| 狀況 | 處理 |
|---|---|
| C02 / C04 | 在對照表中找出重複的鍵，保留正確的一列，重跑 |
| C05 | 把報告列出的類別補進對照表，`note` 欄寫明歸類理由 |
| C03 / C06 | 檢查拼字 |
| D03 / D06 | 檢查 `01_clean.py` 的完整月份規則是否被改動，或原始資料是否被截斷 |
| D07 | 比對 `transactions.csv` 與 `daily.csv` 同一來源的月合計，找出差異的月份 |
| 檢查程式本身出錯 | 不要略過檢查；記錄錯誤訊息，修正程式後重跑，並在 `docs/skill_usage_log.md` 記下這次修正 |

## 放置位置與啟用

- 本資料夾放在專案的 `.claude/skills/budget-data-check/`。在專案根目錄開啟 Claude Code 時會自動載入，說「檢查資料」或「跑資料合併檢查」就會觸發。
- 其他 coding agent：把本檔內容貼給 agent，並指示它依「執行步驟」操作。
- 不使用 AI 時：直接在終端機執行步驟 2 的指令。檢查本身是一般的 Python 程式，不依賴任何 AI 服務。
