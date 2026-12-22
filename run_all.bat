@echo off
rem Windows 版：在專案根目錄雙擊，或在 PowerShell 執行 .\run_all.bat（內容與 run_all.sh 相同）
chcp 65001 > nul
cd /d "%~dp0"
if exist .venv\Scripts\activate.bat (
  call .venv\Scripts\activate.bat
) else (
  echo 找不到 .venv：請先依 README 建立環境（py -m venv .venv，再安裝 requirements.txt）
  goto fail
)
if not exist output mkdir output
python python\01_clean.py || goto fail
python .claude\skills\budget-data-check\scripts\check_data.py > nul || (echo 資料檢查未通過 & goto fail)
python python\02_backtest.py || goto fail
python python\03_scenarios.py || goto fail
python python\04_figures.py || goto fail
python python\06_improved_analysis.py || goto fail
python python\11_backtest_by_source.py || goto fail
python python\07_category_data.py || goto fail
python python\08_category_mode_check.py || goto fail
python python\10_validate_category_presets.py || goto fail
python python\05_build_site.py || goto fail
python -m pytest tests -q > output\pytest_results.txt
if errorlevel 1 (
  type output\pytest_results.txt
  goto fail
)
type output\pytest_results.txt
python python\09_make_report.py || goto fail
where Rscript > nul 2>&1 && (Rscript R\backtest.R && Rscript R\check.R || goto fail) || echo 找不到 Rscript：請安裝 R 後在專案根目錄執行 Rscript R\check.R
echo.
echo 全部完成。
pause
exit /b 0

:fail
echo.
echo 執行失敗：請看上面的錯誤訊息，或截圖給組員／AI 協助。
pause
exit /b 1
