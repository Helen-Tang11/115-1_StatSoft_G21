> **最新結果（2026-12-22，v16）：** 清空 `output/` 後以 `bash run_all.sh` 完整重跑成功；`python -m pytest tests -q`：**95 passed**（Python 3.13、Node.js 可用）。R 4.6.1 在 Windows 執行 `R/check.R`：4 組全部在容差內。以下為 12/21 的舊紀錄，保留作為歷程。

# Test report — second correction round

Run date: 2026-12-21

## Environment used for this run

- Python: 3.13.5
- NumPy: 2.3.5
- pandas: 2.2.3
- SciPy: 1.17.0
- pytest: 9.0.2
- python-docx: 1.2.0
- Matplotlib: 3.10.8
- Node.js: 22.16.0
- Rscript: not installed in this environment

The versions installed in this execution environment differ from some exact pins in `requirements.txt`. These results confirm execution in the environment above; they do not certify a clean installation of every pinned dependency version.

## Automated tests

Command: `python -m pytest tests -q`

Result: **90 passed**.

The round-2 tests include:

- NaN, positive infinity, and negative infinity budgets.
- NaN / infinite historical spending and observed spending.
- Non-finite spending caps and spending-reduction rates.
- Zero, negative, non-integer, and non-finite simulation counts.
- Invalid month lengths, including zero, negative, over 31, and fractional values.
- Invalid or non-first-day forecast month inputs.
- Invalid historical data columns, dates, and spending values.
- JavaScript simulation rejection of non-finite values, invalid month lengths, and zero simulations.

## Preset validation analysis

Command: `python python/10_validate_category_presets.py`

Completed. The point-in-time validation creates 60 held-out source-month observations for the typical profile at each forecast day. Day-10 pooled results:

| Profile | Brier score | Baseline Brier |
|---|---:|---:|
| Typical (median reference amounts) | 0.2257 | 0.2474 |

This tests the preset-generation rule with historical data available before each test month. It does not validate actual users because no user-reported inputs paired with month-end outcomes were available. It tests the typical (median) reference profile applied to every category, not the amounts a user may type in. The earlier small and large profiles were removed in v14 because the calculator no longer offers them.

## Pipeline execution status

The full `bash run_all.sh` attempt did not complete within 120 seconds. A separate attempt to run `python python/06_improved_analysis.py` did not complete within 180 seconds. Therefore the full pipeline is **not certified as a single successful end-to-end run**.

The following round-2 steps were run individually and completed: category data generation, idealized category-mode backtest, preset-rule backtest, website generation, and all 90 automated tests. The main improved-analysis outputs in `output/improved/` were carried forward from the prior v4 package because the complete `06_improved_analysis.py` recalculation did not finish in this run.

R verification was not run because `Rscript` is unavailable. Independent reproduction by a non-primary author remains pending; use `docs/independent_reproduction_template.md` and do not fill it with unverified details.
