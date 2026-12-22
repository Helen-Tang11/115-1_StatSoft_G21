"""10_validate_category_presets.py — point-in-time validation of website preset rules.

For every held-out target month, rebuild the typical (median) reference amounts using ONLY
other-source records dated before that target month. This applies the website's
source-level median preset rule without using future months.

This is an algorithmic backtest of the preset-generation rule, not a test with
real website users. Real-user validation requires voluntarily reported inputs
and month-end outcomes; see docs/preset_user_validation_protocol.md.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from budget_sim import forecast

ROOT = Path(__file__).resolve().parents[1]
SCALE_TWD = 23158.0
N_SIMS = 2000
DAYS = (5, 10, 15, 20)
PROFILE_NAMES = ("typical",)


def point_in_time_donors(data: pd.DataFrame, target_source: str, test_month: str) -> pd.DataFrame:
    cutoff = pd.Period(str(test_month), freq="M").start_time
    return data[(data.source != target_source) & (data.date < cutoff)].copy()


def build_point_in_time_profiles(eligible: pd.DataFrame, categories: list[str], mapping: pd.DataFrame):
    """Rebuild the calculator's source-level median rule at a cutoff."""
    monthly = eligible.groupby(["source", "month"])[categories].sum()
    source_means = monthly.groupby(level=0).mean()
    profile = {name: {} for name in PROFILE_NAMES}
    mapped_sources = mapping.groupby("category").source.apply(lambda x: set(x.astype(str))).to_dict()

    for category in categories:
        contributors = sorted(mapped_sources.get(category, set()) & set(source_means.index.astype(str)))
        if not contributors:
            vals = np.array([0.0])
        else:
            vals = source_means.loc[contributors, category].to_numpy(dtype=float) * SCALE_TWD
        vals = np.round(vals / 100.0) * 100.0
        profile["typical"][category] = float(np.median(vals))

    # The category scaling denominator follows the same pooled donor-source
    # monthly-average definition used by the existing idealized-input check.
    mu = monthly.groupby(level=0).mean().mean()
    return profile, mu


def run(n_sims: int = N_SIMS) -> pd.DataFrame:
    dc = pd.read_csv(ROOT / "data/processed/daily_category.csv", parse_dates=["date"])
    mapping = pd.read_csv(ROOT / "data/consumption_category_map.csv")
    categories = [c for c in dc.columns if c not in ("source", "date", "month")]
    rows = []

    for source, source_data in dc.groupby("source", sort=True):
        months = sorted(source_data.month.unique())
        monthly_totals = source_data.groupby("month")[categories].sum().sum(axis=1)
        for index in range(4, len(months)):
            test_month = months[index]
            test = source_data[source_data.month == test_month].sort_values("date")
            eligible = point_in_time_donors(dc, source, test_month)
            if eligible.empty:
                continue
            profiles, mu = build_point_in_time_profiles(eligible, categories, mapping)
            if mu.isna().any():
                continue

            # No future information is permitted in either donor pool or preset values.
            cutoff = pd.Period(str(test_month), freq="M").start_time
            assert eligible.date.max() < cutoff
            target_history = monthly_totals.loc[months[:index]]
            budget = float(target_history.median())
            actual_month_total = float(monthly_totals.loc[test_month])
            outcome = int(actual_month_total > budget)
            actual_daily = test[categories].sum(axis=1).to_numpy(dtype=float)
            baseline_probability = float((target_history > budget).mean())

            for profile_name in PROFILE_NAMES:
                amounts_twd = pd.Series(profiles[profile_name], dtype=float)
                # Convert the point-in-time website preset amounts to the same
                # dimensionless units used by daily_category.csv.
                amount_units = amounts_twd / SCALE_TWD
                k = amount_units.div(mu.replace(0, np.nan)).fillna(0.0)
                donor = eligible.copy()
                donor["total"] = donor[categories].mul(k, axis=1).sum(axis=1)
                donor["month"] = donor.source.astype(str) + "_" + donor.month.astype(str)
                hist = donor[["date", "month", "total"]]

                for day in DAYS:
                    if day > len(test):
                        continue
                    predicted = forecast(
                        hist=hist,
                        budget=budget,
                        month_start=test.date.iloc[0],
                        spent_by_day=actual_daily[:day],
                        method="month",
                        n=n_sims,
                        rng=np.random.default_rng([20261221, ord(source), index, day, 1]),   # seed index 1 keeps results equal to the earlier "medium" run
                    )["p"]
                    rows.append({
                        "source": source,
                        "month": test_month,
                        "day": day,
                        "profile": profile_name,
                        "budget": budget,
                        "actual_month_total": actual_month_total,
                        "outcome_exceeded": outcome,
                        "predicted_probability": predicted,
                        "baseline_probability": baseline_probability,
                        "preset_amount_total_twd": float(amounts_twd.sum()),
                        "donor_sources": ";".join(sorted(eligible.source.unique())),
                        "donor_cutoff": cutoff.strftime("%Y-%m-%d"),
                    })

    result = pd.DataFrame(rows)
    if result.empty:
        raise RuntimeError("沒有產生任何類別預設驗證結果")
    result["brier_preset"] = (result.predicted_probability - result.outcome_exceeded) ** 2
    result["brier_baseline"] = (result.baseline_probability - result.outcome_exceeded) ** 2
    return result


def main():
    out_dir = ROOT / "output/improved"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = run()
    raw.to_csv(out_dir / "category_preset_validation_predictions.csv", index=False)

    summary = raw.groupby(["profile", "day"]).agg(
        n=("brier_preset", "size"),
        brier_preset=("brier_preset", "mean"),
        brier_baseline=("brier_baseline", "mean"),
        mean_predicted_probability=("predicted_probability", "mean"),
        exceed_rate=("outcome_exceeded", "mean"),
        mean_preset_total_twd=("preset_amount_total_twd", "mean"),
    ).reset_index()
    summary.round(4).to_csv(out_dir / "category_preset_validation.csv", index=False)

    by_source = raw.groupby(["source", "profile", "day"]).agg(
        n=("brier_preset", "size"),
        brier_preset=("brier_preset", "mean"),
        brier_baseline=("brier_baseline", "mean"),
        exceed_rate=("outcome_exceeded", "mean"),
    ).reset_index()
    by_source.round(4).to_csv(out_dir / "category_preset_validation_by_source.csv", index=False)
    print("Point-in-time website preset validation (no donor data on/after test-month start):")
    print(summary.round(4).to_string(index=False))
    print("\nBy source:")
    print(by_source.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
