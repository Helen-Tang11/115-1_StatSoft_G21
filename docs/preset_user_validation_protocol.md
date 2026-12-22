# Category-preset validation: what has and has not been tested

## Three distinct evidence levels

1. **Idealized user-entered amounts** (`output/improved/category_mode_loso.csv`): the held-out source's own historical category averages are treated as if a user knew them accurately. This is an idealized benchmark, not a real-user study.
2. **Website preset-generation rule** (`output/improved/category_preset_validation.csv`): for every held-out month, the typical (median) reference amounts are re-created using only donor-source observations dated before the first day of that month. This prevents future-data leakage and tests the preset rule. It evaluates the typical reference profile only; it does not cover the amounts a user types in.
3. **Actual user-reported amounts and outcomes**: not yet evaluated. The project currently has no consented user input logs paired with that user's actual month-end variable expenditure. Do not describe this as validated until such observations are collected.

The static values displayed by the current website are generated from the available project datasets. They are illustrative reference values. The point-in-time backtest replays the same median generation rule using only information available before each historical test month; it is not a claim that the current full-sample preset numbers were known at those historical dates.

## Suggested voluntary pilot procedure

1. Invite volunteers and explain the purpose, variables collected, storage period, and that this is a course project rather than financial advice.
2. Assign a random participant code. Do not collect names, student IDs, bank credentials, account numbers, or transaction descriptions.
3. On a chosen prediction day, record the monthly variable-expense budget, cumulative variable spending so far, the amount entered for each category, whether each value came from a preset or manual entry, and the website's predicted overspending probability.
4. At month-end, ask the participant to report the final total of the same variable-expense categories and whether it exceeded the stated budget.
5. Compare the predicted probability with the binary month-end outcome using Brier score. Report sample size and uncertainty; do not generalize from a small convenience sample.
6. Keep participation voluntary. Remove a record if a participant withdraws permission.

Use `preset_user_validation_template.csv` as a blank data-collection template. The template contains no participant data.
