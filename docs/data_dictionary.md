# 資料清單與字典
| 代號 | 來源與授權 | 下載日 | SHA-256 前16碼 |
|---|---|---|---|
| A | Kaggle ismetsemedov，Apache 2.0 | 2026-12-03 | 283c388833b83cfb |
| B | Kaggle artemkabseu，CC0 | 2026-12-03 | 549d1e590ac4b88f |
| C | Kaggle daverowelvalois，Other（不重新散布） | 2026-12-03 | b80fb69e7dff3f49 |
| D | GitHub Jayita11，未標示授權（不重新散布） | 2026-12-03 | 0e5daa7b2597339b |

| 欄位（daily.csv） | 型態 | 說明 |
|---|---|---|
| source | 文字 | 資料代號 A–D |
| date | 日期 | 無交易日記 0 |
| essential, nonessential, total | 數值 | 原幣別；A、D 幣別不明 |
| month, day, days_in_month | 文字/整數 | 由日期產生 |
| total_norm | 數值 | total ÷ 該來源每月中位數 |

整合：類別對照 data/category_map.csv（多對一，重複鍵會停止）。缺失與清理列數：output/data_quality.csv。
