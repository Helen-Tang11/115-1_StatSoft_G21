> **已被新版取代（2026-12-22）。** 本檔記錄 12/21 的修正，部分內容已過時：小／中／大預設值已移除；測試數現為 95 項；類別金額改為「本月預計」，規則見 `docs/category_logic_fix_2026-12-22.md`；分來源回測見 `docs/backtest_by_source_2026-12-22.md`。最新數字以 `output/` 與 README 為準。

# Budget Simulator v3 statistical corrections — 2026-12-21

This log records the corrections made to the working copy of `budget_sim_v3`. The original ZIP archive was not modified.

## 1. Temporal leakage in category-mode validation

- Added `eligible_donor_data()` in `python/08_category_mode_check.py`.
- For each target test month, donor observations from the other sources are restricted to dates strictly before the first day of that test month.
- Both the donor category reference averages (`mu`) and the simulation history pool are calculated from this eligible data only.
- Added a regression test confirming that same-month and future donor observations are excluded.
- Re-ran the category-mode validation with 2,000 simulations per forecast case.

Corrected category-mode Brier scores:

| Forecast day | Category-mode Brier | Base-rate Brier | Own-history Brier |
|---:|---:|---:|---:|
| 5 | 0.240 | 0.247 | 0.220 |
| 10 | 0.225 | 0.247 | 0.214 |
| 15 | 0.182 | 0.247 | 0.180 |
| 20 | 0.176 | 0.247 | 0.168 |

Source-level category-mode Brier scores: A 0.159, B 0.219, C 0.191, D 0.454. The corrected day-10 result is 0.225; the old 0.215 is superseded and must not be reported as the corrected result. Dataset D remains a clear weak case compared with its base-rate Brier of 0.234.

## 2. Prediction interval coverage by condition

- Updated `python/06_improved_analysis.py` to export coverage by budget multiplier and prediction day, and by source, budget multiplier, and prediction day.
- New files: `coverage90_by_condition.csv`, `coverage90_by_condition_wide.csv`, `coverage90_by_source_condition.csv`, and `coverage90_by_source_condition_wide.csv` in `output/improved/`.

For each budget multiplier (1.0 and 1.2), aggregate coverage was:

| Budget multiplier | Day 5 | Day 10 | Day 15 | Day 20 |
|---:|---:|---:|---:|---:|
| 1.0 | 92.6% | 92.6% | 89.7% | 88.2% |
| 1.2 | 92.6% | 92.6% | 89.7% | 88.2% |

The values are identical across budget multipliers because the 90% interval is calculated from the simulated distribution of final expenditure; changing the budget threshold does not change that expenditure distribution. Source-level coverage is recorded in the corresponding CSV. Each aggregate condition has 68 forecast instances; source-level sample sizes differ.

## 3. Bootstrap method description and selection

- Updated the method description in `python/budget_sim.py`, `README.md`, the website template, and the generated report.
- The method is now described as **month-conditioned daily bootstrap**: first select a historical month, then sample individual daily observations with replacement from that month.
- The method retains the selected month's overall spending level but does **not** preserve the original chronological order or the full monthly spending sequence.
- The report now distinguishes Brier score (probability accuracy) from 90% interval coverage (uncertainty calibration). Daily bootstrap has a slightly lower Brier score (0.167 versus 0.169), while month-conditioned daily bootstrap has higher aggregate interval coverage (90.8% versus 86.4%). Its selection remains exploratory because it was made after inspecting the same validation results.

## 4. Category preset interpretation

- Updated `python/07_category_data.py` to identify the preset basis as `illustrative_source_level_min_median_max` and to export `source_count` and `months_with_spend` for each category.
- Updated the report and website to explain that small/medium/large are source-level illustrative reference values, not representative individual or household spending levels.
- The report now displays the number of contributing sources and the proportion of source-months with recorded spending for each category.
- Users are advised to prioritize their own category amounts. The existing preset values were not presented as a representative total household budget.

## 5. Regenerated deliverables and tests

- Regenerated `site/calculator.html` from the updated template and category data.
- Regenerated `docs/report/報告.docx` and `docs/report/報告.pdf`.
- Added a temporal-cutoff regression test. Test suite result: **32 passed**.

## 6. Work not certified by this correction

- The full `run_all.sh` pipeline was not certified as a single clean end-to-end run.
- Independent reproduction by a non-primary author has not been performed.
- R verification, licensing/redistribution permissions, final website homepage, slides, video, manifest, GitHub release, and personal/team documentation are outside these five statistical corrections and remain to be completed or verified separately.

## 7. Round-2 corrections: preset validation and input validation

### Website preset validation

- Added `python/10_validate_category_presets.py`.
- For each held-out month, it reconstructs small/medium/large category profiles from donor-source records strictly earlier than the first day of the test month. The same source-level min/median/max rule is used, but the values are recalculated at each historical cutoff to avoid future information.
- It evaluates all-small, all-medium, and all-large profiles at days 5, 10, 15, and 20; outputs include `category_preset_validation_predictions.csv`, `category_preset_validation.csv`, and `category_preset_validation_by_source.csv`.
- Day-10 pooled Brier results: small 0.2125, medium 0.2257, large 0.2807; the baseline Brier is 0.2474 for each profile. There are 60 held-out source-month observations per profile/day.
- This tests the preset-generation rule, not actual user behaviour. The website allows mixed per-category selection, which is not exhaustively evaluated. Real users' stated amounts paired with their month-end totals have not been collected. A blank template and protocol were added.

### Python and browser input validation

- Hardened `simulate_month`, `forecast`, `future_days`, and `linear_forecast` against NaN, infinity, invalid shapes, negative values, non-positive/non-integer simulation counts, invalid month lengths, and malformed forecast dates.
- Hardened browser JavaScript input validation for finite budget/spending/category amounts, calendar dates, day/month bounds, simulation count, bootstrap arrays, and scale parameters.
- Added `tests/test_input_validation_round2.py` covering Python and Node.js validation.
- Test suite result at the end of round 2: 90 passed; round 3 adds two regression tests (92 passed).

### Reproduction status

- `python python/07_category_data.py`, `python python/08_category_mode_check.py`, `python python/10_validate_category_presets.py`, `python python/05_build_site.py`, `python -m pytest tests -q`, and `python python/09_make_report.py` completed individually.
- The full `bash run_all.sh` run exceeded a 120-second execution window, and a separate `python python/06_improved_analysis.py` run exceeded 180 seconds. The complete analysis pipeline is not certified as end-to-end reproducible from this run. The primary improved-analysis outputs are carried forward from v4.
- Rscript is unavailable in this environment. Independent reproduction by a non-primary author has not been performed. See `docs/test_report.md` and `docs/independent_reproduction_template.md`.


## 8. Round-3 correction: live budget indicators on the website

- Updated `site/template.html` and `site/calculator.html` so the two summary indicators use a shared, testable `basicMetrics()` calculation.
- “剩下每天平均還能花” now recalculates as `(本月預算 − 到今天已花金額) ÷ 剩餘天數`. It can display a negative daily amount when spending has already exceeded the budget, rather than incorrectly clamping the result to zero. On the last day of the month it displays “今天是月底”.
- “簡單外推” now explicitly displays `目前日均 × 本月天數`, with the current daily average shown beneath the projected month-end total.
- Each recalculation clears previous outputs first, so invalid input no longer leaves old values on screen and makes them look unchanged. Both indicators update when the budget, spent amount, or date changes. Changing only category presets does not affect these two indicators by design; category amounts are used by the Monte Carlo simulation instead.
- Added Node.js regression tests verifying that changing spent amount or date changes the two results, and that the daily allowance becomes negative after overspending.
- Test suite result after this correction: **92 passed**.

## 8. v14: small and large reference values removed

- The calculator no longer offers small/medium/large choices, so the small and large columns were dead data. They were removed from `output/category_presets.csv`, `python/07_category_data.py`, `python/05_build_site.py`, the site template, the validation script, the report and the tests.
- The old "medium" value is kept and renamed `typical` (median of the sources' average monthly spending per category). It is still needed: when no category is entered, the calculator uses it as the default future-spending pattern. Values are unchanged (checked against v12), and the day-10 validation Brier score stays 0.2257.
- Not changed: how category amounts enter the simulation (see the open decision on category semantics).
