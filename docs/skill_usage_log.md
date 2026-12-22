# AI skill 使用紀錄：budget-data-check

課程要求：同一個 skill 至少用兩組不同輸入執行，其中一組是邊界或異常案例。每次執行都要記錄輸入、結果，以及人的判斷。

> 第 1、2 次由 AI（Claude Opus 5.5）在 2026-12-03 建立 skill 時執行，「人的判斷」欄位由組員確認後填寫。
> 組員之後自己執行時，請在下面新增紀錄，例如修改 category_map.csv 之後、決定是否排除 D 之後。

---

## 第 1 次：正常案例（本專題實際資料）

| 項目 | 內容 |
|---|---|
| 日期 / 執行者 | 2026-12-03 / Claude（AI），組員：＿＿＿ 確認 |
| 輸入 | `data/category_map.csv`（58 列）、`data/processed/daily.csv`、`transactions.csv`、四份原始檔（7,206 筆） |
| 指令 | `python .claude/skills/budget-data-check/scripts/check_data.py --report docs/skill_runs/2026-12-03_run1_project_data.md` |
| 結果 | 結束代碼 0：可以進行分析。FAIL 0、WARN 5 |
| 完整報告 | `docs/skill_runs/2026-12-03_run1_project_data.md` |

**WARN 與人的判斷（請組員填寫）**

| WARN | 內容 | 決定（保留／修正／排除） | 理由 |
|---|---|---|---|
| R02 | B 有 14 筆 0 元交易，清理時已排除 | ＿＿＿ | ＿＿＿ |
| R03 | 530 筆同日同類同額交易，多數是 B 的 1 元公車票 | ＿＿＿ | 建議：抽查 10 筆，記錄抽查結果 |
| O01-A | 7 筆大額，例如 Travel 2,500、Health 2,450、Tech 2,222 | ＿＿＿ | ＿＿＿ |
| O01-B | 5 筆大額，例如 Other 1,156、Bought for myself 1,129 | ＿＿＿ | `Other` 用途不明，歸類需說明 |
| O01-C | 25 筆大額，例如 Home 10,000 | ＿＿＿ | ＿＿＿ |

---

## 第 2 次：異常案例（故意做壞的資料）

| 項目 | 內容 |
|---|---|
| 日期 / 執行者 | 2026-12-03 / Claude（AI），組員：＿＿＿ 確認 |
| 輸入 | `examples/broken_category_map.csv`、`examples/broken_daily.csv` |
| 故意製造的錯誤 | ① B/Cafe 在對照表出現兩次（一次 nonessential、一次 essential）② 刪除 A/Sport 的對照 ③ 每日表刪掉 A 的 2023-03-15 ④ B 的 2025-06-10 非必要支出改成 −50 |
| 預期 | 結束代碼 1，四個錯誤全部被抓到；C04 應指出列數膨脹 169 列（= B 的 Cafe 交易筆數） |
| 實際結果 | 結束代碼 1：停止分析。FAIL 7、WARN 5 |
| 完整報告 | `docs/skill_runs/2026-12-03_run2_broken_data.md` |

| 故意的錯誤 | 被哪幾項抓到 | 報告的說明 |
|---|---|---|
| ① 重複鍵 | C02、C04 | 重複的鍵 B/Cafe；合併前 7,206 列、合併後 7,375 列，膨脹 169 列 |
| ② 漏對照 | C05 | 未對照：A/Sport（32 筆） |
| ③ 缺一天 | D03、D06、D07 | A 缺 1 天（如 2023-03-15）；A 2023-03 只有 30/31 天；A 加總差 24.10 |
| ④ 負值 | D04、D07 | 1 天為負；B 加總差 73.00 |

**判定：** 通過。四個錯誤都被抓到，而且有 FAIL 時程式以代碼 1 結束，`run_all.sh` 會在這裡停下，不會產生後續的圖。
這組輸入另外寫成自動測試 `tests/test_skill_data_check.py`（T16、T17），之後修改檢查程式時，可以確認 skill 仍然有效。

**沒被抓到、但值得注意的地方（skill 的限制）：** 如果把某個類別歸錯組（例如把 Coffe 改成 essential），所有檢查都會通過，因為這是「判斷」錯誤，不是「結構」錯誤。歸類是否合理仍要由人檢查 `category_map.csv` 的 `note` 欄。

---

## 第 3 次之後（組員自行新增）

| 日期 | 執行者 | 輸入 / 修改了什麼 | 結果 | 人的判斷與後續動作 |
|---|---|---|---|---|
| | | | | |
