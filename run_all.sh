#!/usr/bin/env bash
# 依序重跑全部流程（在專案根目錄執行：bash run_all.sh）
set -euo pipefail
python python/01_clean.py
# 資料合併檢查：有 FAIL 會以代碼 1 結束，set -e 讓整條流程停在這裡
python .claude/skills/budget-data-check/scripts/check_data.py > /dev/null || { echo "資料檢查未通過，已停止。請執行 check_data.py 查看完整報告"; exit 1; }
python python/02_backtest.py            # 原版回測（逐日抽樣）
python python/03_scenarios.py           # 原版情境 S1–S4
python python/04_figures.py             # 原版圖表
python python/06_improved_analysis.py   # 第二版回測、情境、主計總處對照
python python/11_backtest_by_source.py  # 分來源的滾動起點回測摘要
python python/07_category_data.py       # 消費類別資料與「典型參考」金額
python python/08_category_mode_check.py # 理想化使用者自填金額的留一來源驗證
python python/10_validate_category_presets.py # 典型參考金額規則的無洩漏回測
python python/05_build_site.py          # 產生 site/calculator.html
mkdir -p output
python -m pytest tests -q | tee output/pytest_results.txt
python python/09_make_report.py         # 報告草稿（docs/report/報告.docx）
if command -v Rscript >/dev/null 2>&1; then
  Rscript R/backtest.R
  Rscript R/check.R
else
  echo "找不到 Rscript：略過 R 交叉檢核（請安裝 R 後，在專案根目錄執行 Rscript R/check.R）"
fi
