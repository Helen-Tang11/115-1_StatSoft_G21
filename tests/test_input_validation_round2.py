"""Regression tests for finite inputs, simulation counts, month length, and web parity."""
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "python"))
from budget_sim import future_days, forecast, simulate_month  # noqa: E402


def base_pool():
    return np.array([[1.0, 2.0], [2.0, 3.0]])


@pytest.mark.parametrize("budget", [np.nan, np.inf, -np.inf, 0, -1])
def test_simulate_rejects_nonfinite_or_nonpositive_budget(budget):
    with pytest.raises(ValueError):
        simulate_month(base_pool(), budget, 30)


@pytest.mark.parametrize("days", [0, -1, 32, 2.5, np.nan, np.inf])
def test_simulate_rejects_invalid_month_lengths(days):
    with pytest.raises(ValueError):
        simulate_month(base_pool(), 100, days)


@pytest.mark.parametrize("n_sims", [0, -1, 1.5, np.nan, np.inf, True])
def test_simulate_rejects_invalid_simulation_count(n_sims):
    with pytest.raises(ValueError):
        simulate_month(base_pool(), 100, 30, n_sims=n_sims)


@pytest.mark.parametrize("pool", [
    np.array([[np.nan, 1.0]]),
    np.array([[np.inf, 1.0]]),
    np.array([[-np.inf, 1.0]]),
])
def test_simulate_rejects_nonfinite_historical_expenditure(pool):
    with pytest.raises(ValueError):
        simulate_month(pool, 100, 30)


@pytest.mark.parametrize("spent", [[np.nan], [np.inf], [-np.inf], [-1.0], [[1.0, 2.0]]])
def test_simulate_rejects_invalid_spent_by_day(spent):
    with pytest.raises(ValueError):
        simulate_month(base_pool(), 100, 30, spent_by_day=spent)


@pytest.mark.parametrize("cap", [np.nan, np.inf, -np.inf, -1.0])
def test_simulate_rejects_invalid_daily_cap(cap):
    with pytest.raises(ValueError):
        simulate_month(base_pool(), 100, 30, daily_cap=cap)


@pytest.mark.parametrize("cut", [np.nan, np.inf, -np.inf])
def test_simulate_rejects_nonfinite_cut(cut):
    with pytest.raises(ValueError):
        simulate_month(base_pool(), 100, 30, nonessential_cut=cut)


def history():
    dates = pd.date_range("2024-01-01", periods=90)
    return pd.DataFrame({"date": dates, "month": dates.strftime("%Y-%m"), "total": np.ones(90)})


@pytest.mark.parametrize("budget", [np.nan, np.inf, -np.inf, 0])
def test_forecast_rejects_nonfinite_or_nonpositive_budget(budget):
    with pytest.raises(ValueError):
        forecast(history(), budget, "2025-04-01")


@pytest.mark.parametrize("n", [0, -1, 2.2, np.nan, np.inf, True])
def test_forecast_rejects_invalid_simulation_count(n):
    with pytest.raises(ValueError):
        forecast(history(), 100, "2025-04-01", n=n)


@pytest.mark.parametrize("spent", [[np.nan], [np.inf], [-np.inf], [-1], [[1, 2]]])
def test_forecast_rejects_invalid_spent_values(spent):
    with pytest.raises(ValueError):
        forecast(history(), 100, "2025-04-01", spent_by_day=spent)


@pytest.mark.parametrize("month_start", ["not-a-date", "2025-02-30", "2025-04-02"])
def test_forecast_requires_valid_first_day_of_month(month_start):
    with pytest.raises(ValueError):
        forecast(history(), 100, month_start)


@pytest.mark.parametrize("bad_hist", [
    pd.DataFrame({"date": ["2024-01-01"], "month": ["2024-01"], "total": [np.nan]}),
    pd.DataFrame({"date": ["2024-01-01"], "month": ["2024-01"], "total": [np.inf]}),
    pd.DataFrame({"date": ["bad-date"], "month": ["2024-01"], "total": [1.0]}),
    pd.DataFrame({"date": ["2024-01-01"], "total": [1.0]}),
])
def test_forecast_rejects_bad_historical_data(bad_hist):
    with pytest.raises(ValueError):
        forecast(bad_hist, 100, "2025-04-01")


def test_future_days_rejects_nonfinite_history():
    bad = history()
    bad.loc[0, "total"] = np.inf
    with pytest.raises(ValueError):
        future_days(bad, pd.date_range("2025-04-01", periods=3))


def test_future_days_rejects_zero_simulations():
    with pytest.raises(ValueError):
        future_days(history(), pd.date_range("2025-04-01", periods=3), n=0)


def test_month_conditioned_forecast_still_runs_after_validation():
    result = forecast(history(), 40, "2025-04-01", spent_by_day=[3] * 5, method="month", n=25,
                      rng=np.random.default_rng(4))
    assert len(result["totals"]) == 25
    assert np.isfinite(result["p"])


def test_javascript_rejects_nonfinite_inputs():
    html = (ROOT / "site/template.html").read_text(encoding="utf-8")
    js = re.search(r"// SIM-START.*?\n(.*?)// SIM-END", html, flags=re.S).group(1)
    script = js + "\nconst a=new Float64Array([1]), m=[[0]];\n"
    script += "const cases=[{budget:NaN},{budget:Infinity},{budget:10,spent:NaN},{budget:10,spent:0,day:1,days:32},{budget:10,spent:0,day:1,days:30,n:0}];\n"
    script += "for(const c of cases){try{simulate({...c,ess:a,non:a,months:m,scale:1,day:c.day??1,days:c.days??30,cut:0,n:c.n??10,seed:1});console.log('NO')}catch(e){console.log('OK')}}"
    actual = subprocess.check_output(["node", "-e", script], cwd=ROOT, text=True).strip().splitlines()
    assert actual == ["OK"] * 5
