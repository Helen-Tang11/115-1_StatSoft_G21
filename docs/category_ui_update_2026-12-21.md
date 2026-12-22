> **已被新版取代（2026-12-22）。** 「Calculation and validation」一節已不適用：類別金額不再加進已花金額，未勾選的類別沿用典型參考金額，類別總額超過預算只提示不阻擋。最新規則見 `docs/category_logic_fix_2026-12-22.md`。

# Category UI update (2026-12-21)

## Interface
- Input order is 本月預算 → 今天日期 → 到今天已經花了 → 類別.
- The 類別 panel is collapsible.
- Built-in selectable categories are limited to 餐飲外食、服飾與購物、娛樂休閒與旅遊、醫療健康、學習與教育.
- Built-in category amounts start at 0; their amount field appears only after the user selects the category.
- Users can add custom categories. A custom category has only a name and 金額（元）; its amount starts at 0. There is no 資料項目 field or necessary/nonessential selector.
- The panel displays 類別總金額.

## Calculation and validation
- Selected built-in amounts and custom-category amounts are added internally to 到今天已經花了. The visible 到今天已經花了 input remains the user's entered actual-to-date amount.
- The internal effective-spent amount is used for the remaining daily allowance, simple linear projection, and simulation starting balance.
- If no category is selected or entered, the original aggregate simulation is retained, based on the visible budget and actual-to-date spending only.
- Each category amount must be a finite number greater than or equal to zero. The category total cannot exceed 本月預算. The visible actual-to-date amount plus the category total also cannot exceed 本月預算; otherwise the calculator displays a warning and clears stale results.
- Custom categories do not have matching historical subcategory data. Their future-spending pattern is approximated by distributing the custom total across the available historical category profiles in proportion to their historical monthly means. This is a modeling proxy, not observed category-specific behavior.

## Verification
- Python tests: 92 passed.
- Generated calculator JavaScript passed `node --check`.
- Confirmed the generated page contains the five requested built-in category labels, 新增類別 and 類別總金額, and no 資料項目 label.
- A headless browser interaction check was attempted but did not complete in the execution environment; do not treat browser-level interaction testing as completed.
